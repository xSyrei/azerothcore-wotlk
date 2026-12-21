# Client patch: classless "Hero"

The server only lets players create the Hero (see `data/sql/db-world/hero_class.sql` and
`CharacterCreating.Disabled.ClassMask` in `worldserver.conf`). This patch makes the game client
match: the class is called **Hero**, and it is the only class available for every race on the
character creation screen. All other class buttons show as unavailable. It also adds Emberforge's
custom items (`Item.dbc`, `ItemDisplayInfo.dbc`) with their models and icons.

## The patch

`build_patch.py` writes four archives, split by how often each part changes, so a small update only changes the
small archive (players download less, and git stores less):

| Archive | Installed as | Holds | Changes |
|---|---|---|---|
| `dist/patch-enUS-4.MPQ` | `Data\enUS\patch-enUS-4.MPQ` | DBC tables, icons, GlueXML and FrameXML, login art | Almost every update |
| `dist/patch-5.MPQ` | `Data\patch-5.MPQ` | Spell effect models and textures, spell sounds | When visuals are added |
| `dist/patch-6.MPQ` | `Data\patch-6.MPQ` | Item, creature and login scene models, mount and NPC textures | Rarely |
| `dist/patch-4.MPQ` | `Data\patch-4.MPQ` | HD character models | Rarely |

An archive whose contents did not change is not rewritten. **Install:** copy each into its folder and delete the
client's `Cache\` folder. `patch-enUS-4` must be a language patch: the client reads its tables (`DBFilesClient`) from
the language archives, which take priority over patches placed directly in `Data\`, so a `Data\patch-X.MPQ` would be
ignored for class and item data. Everything in `patch-4/5/6` sits at Emberforge's own paths, so which archive outranks
which never matters for them. `publish-client.ps1` ships all of them to players through the launcher (see the
launcher's `docs/CLIENT_DISTRIBUTION.md`).

### Rebuilding it

1. **Get the original DBC files.** Your local Docker server already has them extracted:
   ```bash
   docker cp ac-worldserver:/azerothcore/env/dist/data/dbc ./dbc
   ```
   They are also in the `data.zip` of the matching
   [wowgaming/client-data](https://github.com/wowgaming/client-data/releases) release. Use the
   DBCs of the same language as the client (enUS).
2. **Build** (Python 3 with Pillow and numpy):
   ```bash
   python3 build_patch.py ./dbc
   ```
   This patches the DBCs (ChrClasses, CharBaseInfo and CharStartOutfit with `patch_hero_class.py`;
   Item and ItemDisplayInfo with `patch_items.py`; Spell, SpellIcon and the spell visual tables with
   `patch_spells.py`), builds the spell effect models, converts the custom models, turns `icons/*.png` and `icons/spells/*.png` into BLP icons and packs
   everything into the archives above with `make_mpq.py` (zlib-compressed sectors, as Blizzard's
   patches; Spell.dbc alone is 48 MB uncompressed, and a `(listfile)` so it opens in Ladik's MPQ
   Editor).

## Custom items and models

- **Items:** add the item's `item_template` SQL under `data/sql/db-world/`, and its row to `ITEMS`
  in `patch_items.py` (otherwise the client shows a red "?").
- **Models:** export the model from modern WoW with [wow.export](https://www.kruithne.net/wow.export/)
  as OBJ (it writes the `.obj`, `.mtl`, `.json` and PNG textures), put the folder in `models/`,
  add it to `MODELS` in `build_patch.py` and a display row to `DISPLAYS` in `patch_items.py`.
  `models/wowexport_to_m2.py` rebuilds it as a 3.3.5a M2: mesh, materials (opaque, alpha,
  additive, unlit, two-sided) on one static bone. Not carried over: layers with animated color
  (flashes and pulses showed as solid planes in game), bone animation, particles and ribbons
  (wow.export does not export them) and extra texture layers such as reflections.
- **Preview:** `python3 models/render_m2.py <model.m2> <texture dir> preview.png` renders a model
  from the converted files. That is how the icons in `icons/` were made.
- **Icons:** 64x64 PNGs in `icons/`, named like the `DISPLAYS` icon (`INV_Sword_1H_Veridus.png`).

## Custom spells (Demon Hunter)

`patch_spells.py` defines Emberforge's own spells, each a copy of a Blizzard spell (attributes,
visuals, targeting) with some columns changed: the Demon Hunter's, ids 90100 and up. It writes them
to the client's Spell.dbc and SpellIcon.dbc (new icons from `icons/spells/`, by their Blizzard
names; icons the client already has are found in SpellIcon.dbc) and, with `--sql`, the same rows
for the server's `spell_dbc` table:

```bash
python3 patch_spells.py ./dbc /tmp/out --sql ../data/sql/db-world/titan_demon_hunter_spells.sql
```

After changing a spell, regenerate that SQL **and** rebuild the patch: client and server must agree.
The Demon Hunter's abilities cost and generate Rage (Fury, the client's Runic Power, before) and deal
Shadow damage (Chaos, every school, before). The Wildcard pool and the
Classless window get the spells from `CUSTOM_ABILITIES` in `src/wildcard.cpp` (spec tabs Havoc and Vengeance).

### Trails and visuals

Demon's Bite, Chaos Strike and Blade Dance leave a trail behind the blade, Fel Rush one behind the
body, and Eye Beam shoots a beam from the face (`EFFECTS` in `patch_spells.py`). Each is its own
effect model, `Spells\Emberforge\<model>.m2`, built by `models/spell_effects.py`, laid out like
Blizzard's own `Spells\RibbonTrail.m2`. A trail (from `spells/<model>.png`) has no mesh, only a
ribbon emitter that follows the weapon or the chest. The beam is additive layers of crossed planes
20 yards long, after Legion's Eye Beam: a faint green glow, two fel flows (the fel swirl smeared
into streaks) scrolling outward fast at different speeds, a bright yellow-white core, and the orb
texture as a flare at the eyes, on the head attachment (where the mage's Dragon's Breath sits), so
it turns with the Demon Hunter. It bursts out of the eyes to full length in 0.15 sec flaring wide,
flickers and jitters in width while it lasts, tapers to a fading point at its far end, and narrows
and fades out over the channel's last 0.3 sec. (`DH_EyeBeam_Streak.png` is not used.)

Darkness lies on the ground (`ground_zone()`): flat layers just above it, each
a texture tinted, faded and slowly turning (on global sequences, so it never restarts), rounded off
at the edges when the texture tiles. Darkness is retail's dark purple ground (from
`cfx_demonhunter_darkness_state`) under two layers of its shadow smoke turning opposite ways, shown
by the persistent area for its 8 sec (the visual's persistent-area kit, Death and Decay's world
slot; none of Death and Decay's own ground decal, tint or sound). Immolation Aura casts a fel
shockwave (`ground_burst()`), then burns the Demon Hunter while it lasts with Blizzard's fel flames
(the Burning Crusade demons' Fel Flames around the body, fel fire on the hands). Retail's particles
(smoke, flames) are not in wow.export's exports: only their textures (`spells/DH_Darkness_*`,
`spells/DH_ImmolationAura_*`).

Demon Spikes' spikes (on the back) and Fiery Brand's sigil (over the target's head) are retail models a kit
attaches (`exported_model()`, from `spells/DH_DemonSpikes/` and `spells/DH_FieryBrand/`).

Fel Barrage's fel ball is a spell missile (`exported_model()` with a trail): retail's `fel_balllightning_creature`
(wow.export's OBJ, JSON and textures in `spells/DH_FelBarrage_Ball/`), scaled to 1.2 yards, turning,
each layer with its own texture, tint and scrolling, and Fel Rush's trail as a ribbon behind it. It
is the missile of a copy of Frozen Orb's visual (`set` in `VISUALS`), dropped from 10 yards above the
Demon Hunter onto spots on the ground around them, a fel fire burst where each lands.

Each spell's look is one of `VISUALS`: a copy of a Blizzard visual whose kits (precast, cast,
impact) carry our trails and Blizzard's own fel effect models (fel flames on the hands, fel fire
hits on targets, a demon's bite), as new rows in SpellVisual, SpellVisualKit and
SpellVisualEffectName.

Their sounds are `SOUNDS`: `sounds/*.wav`, converted from retail's `.ogg` (the 3.3.5a client plays
`.wav` and `.mp3`) with `ffmpeg -i x.ogg -af volume=<gain>dB -map_metadata -1 -fflags +bitexact
-acodec pcm_s16le x.wav`, the gain bringing the peak to -1 dB (retail's files peak above full scale
and would clip, crackling). They are binary in `.gitattributes`: git's line-ending conversion
would cut bytes out of them, which plays as static. Eye Beam's channel sounds (`*_1shot_*`, 4 to 5
sec in retail, which cuts them off when the beam stops) are cut to its 2 sec channel with
`-t 2.0 -af volume=<gain>dB,afade=t=out:st=1.7:d=0.3`. Packed under
`Sound\\Spells\\Emberforge`, as new SoundEntries rows. An entry holds up to 10 files and the game
plays one at random each time; a kit's sound plays when the kit does (cast, channel start, end).

Trail textures run from the weapon (left edge) to the end of the trail (right edge), blade tip at
the top; the build turns them the way the client lays them. `weapon_trail()` sets how much of the
blade the trail covers (`length`, yards from the grip), `body_trail()` how far it reaches above and
below the chest (`height`); both how long the model lives (`duration`) and how fast a stretch of
trail fades (`lifetime`).

The other `spells/DH_FelRush_*.png` (layers of retail's Fel
Rush dash) are not used yet.

## Animated creature models (Demon Hunter demon forms)

The Demon Hunter's Metamorphosis forms (retail `creature/dhmaledps` and `dhfemaledps`) are in
`models/demonhunter_meta/male` and `female`: wow.export **glTF** exports (`Metamorphosis.gltf`, its
`.bin` buffers, one per animation), the export's `Metamorphosis.json` and the textures in `textures/`.
Only the animations the converter uses are kept (see `ANIMATIONS` in the converter).

`models/creature_gltf_to_m2.py` rebuilds each as an animated 3.3.5a M2: the skinned mesh (split into
submeshes of at most 53 bones), all bones with their keyframes (wow.export writes the M2 bone tracks
unchanged, only with Y up, so nothing is resampled), the sequences, key bones and attachments (weapons
in the hands, spell hands, breath, name plate, on the retail helper bones). Retail animation ids
above 505 do not exist in 3.3.5a and get free slots instead:

| 3.3.5a animation | From retail |
|---|---|
| AttackThrown (107) | GlvThrowMain (Throw Glaive) |
| CustomSpell01 (213) | FelRushLoop |
| CustomSpell02 to 04 (214 to 216), 3 variations each | DHBladeDance1 to 3 |
| CustomSpell05, 06 (217, 218) | BackFlipStart, BackFlipLoop (Vengeful Retreat) |

Missing ones are filled in from similar ones (the male export has no Attack1H, the female no
AttackOff; Dead is Death's last frame, held). The tattoo glow is drawn additive on the second UV set.
Not carried over: particles (eye glow, smoke), ribbons, events, cameras.

**Blade Dance in demon form:** while a character moves, the client always gives its legs to the movement
animation, so a spell animation plays on the upper body only. Each demon form therefore has a Blade Dance variant
(`DHMetaMaleBladeDance`, `DHMetaFemaleBladeDance`, displays 90203 and 90204, the base form's textures) in which
every stance and movement animation is the dance (`BLADE_DANCE_EVERYWHERE`, with move speeds that keep its pace
at walking and running speed). The server shows it for the dance's 0.9 sec (`spell_titan_dh_blade_dance`), in
or out of demon form: it is the only way the dance plays on the whole body while moving (nothing in the model
or AnimationData did it: whole-body rows, play-once or looping sequences, Whirlwind's behavior or root bone).

`patch_creatures.py` adds their CreatureModelData and CreatureDisplayInfo rows (copies of the warlock's
Metamorphosis demon: its sounds, blood, footprints) and, with `--sql`, the same rows for the server:

```bash
python3 patch_creatures.py ./dbc /tmp/out --sql ../data/sql/db-world/titan_demon_hunter_displays.sql
```

| Display | Model |
|---|---|
| 90201 | `Creature\DemonHunterMeta\DHMetaMale.m2` |
| 90202 | `Creature\DemonHunterMeta\DHMetaFemale.m2` |

The Demon Form aura (spell 90115, hidden) puts the character in the one of its gender: Eye Beam wears it
for its channel, Chaos Nova for a second (`src/demon_hunter.cpp`). In game, `.morph 90201` or
`.morph 90202` shows one on your character (`.demorph` to undo). Their size
is `CreatureModelScale` in `CREATURES`.

**Preview:** `python3 models/render_creature.py <model.m2> <texture dir> out.png <anim id>[/variation]
[frames] [angle] [size]` reads a converted model back and renders frames of one of its animations.

## Demon Hunter animations on the character models

Retail Demon Hunters have their own animations (Blade Dance's three dashes, Fel Rush, the backflip, the glaive
throw and strikes). `models/retarget_character.py` adds them to Blizzard's 3.3.5a character models: it takes
them from a retail character exported by wow.export as glTF (`models/characters/<race>_<gender>/retail`,
pruned to the animations used) and patches the 3.3.5a model from the client (`<Race><Gender>.m2`, original),
written to the patch at its own path (`CHARACTERS` in `build_patch.py`).

M2 bones have no rest rotation and the retail skeletons keep the old joints in nearly the same places, so each
old bone is matched to the retail bone at its place and takes its orientation; the hips also take its
movement. Swaying bones (hair, cloth) keep swaying. The model is patched in place: the new sequences and their
data go after the old, nothing old moves (the `.anim` files still match).

The animations go in slots no Blizzard model uses, the same in the demon forms, and the spell visuals play them
(`ANIM_*` in `patch_spells.py`):

| Slot | Animation | Played by |
|---|---|---|
| CustomSpell03 (215) | DHBladeDance 1, 2 and 3 in a row (3 variations) | Blade Dance |
| CustomSpell04 (216) | FelRushLoop | Fel Rush |
| CustomSpell05, 06 (217, 218) | BackFlipStart, BackFlipLoop | Vengeful Retreat (start) |
| CustomSpell07 (219) | GlvThrowMain, GlvThrownOff | Throw Glaive |
| CustomSpell08 (220) | CombatAbilityGlv01, GlvOff01 | Demon's Bite |
| CustomSpell09 (221) | CombatAbilityGlvBig01 to 03 | Chaos Strike |
| CustomSpell10 (222), Custom1 (154) | FelRushEnd, DHMeteorStrike | (not used yet) |

Their rows in the client's AnimationData.dbc are patched (`ANIMATION_ROWS` in `patch_spells.py`) to copy the
Blizzard animation each stands in for (Whirlwind, Attack1H, Special1H, AttackThrown, JumpStart, Jump): the same
weapon and body flags make them upper-body actions that play over running and over the idle and ready stances,
and that animation is the fallback a model without the new one plays.

Night Elf male and female, now in their HD models (`character_gltf_to_m2.py` puts these same sources in these slots
for any race whose export has them: retail's Night Elves do). The patched old models were written over Blizzard's
own path and never won over Blizzard's patches in `Data\\`, so they never showed; `CHARACTERS` is empty and the old
models stay only as the HD conversion's reference. Other races play the fallback (Whirlwind for Blade Dance, and so
on).

The retail export is pruned to the skeleton and these animations (`models/prune_gltf.py --skeleton`; the bone
pivots are read from the glTF's nodes, so its mesh `.bin` is not needed):

```bash
python3 models/prune_gltf.py <export>/nightelffemale_hd.gltf models/characters/nightelf_female/retail --skeleton \
    0-0 1008 1010 1014 1018 1022 1024 1028 1038 1040 1042 1044 1056 1058 1060 1062
```

## HD character models (retail)

Retail's HD player models in place of Blizzard's 3.3.5a ones (`build_patch.py`'s `HD_CHARACTERS`: every playable race,
men and women). `models/character_gltf_to_m2.py` converts a wow.export glTF of
`character/<race>/<sex>/<race><sex>_hd.m2`; its output is kept in `models/characters_hd/<race>_<sex>/` (the exports are
~100 MB each) and goes into an archive of its own, `dist/patch-4.MPQ`, installed as **`Data\\patch-4.MPQ`** (the main
Data folder), at a path of its own,
`Character\\<Race>\\<Sex>\\HD\\<Race><Sex>HD.m2`: a model at Blizzard's path (`BloodElfMale.m2`) never won over
Blizzard's patches in `Data\\` (the game kept the old one), so `patch_characters.py` points the race's CreatureModelData
rows (players' displays and NPCs) at the HD file. `.morph 90210` / `90211` show the models alone (no body skin: a morph
is not painted).

- **Texture layout.** Retail's body texture is 2048 x 1024: the left half is the 3.3.5a square layout at half width, the
  head has the right half. The body's vertices move to the 3.3.5a layout (u doubled), so the client's own painting
  works: old armor textures land where they always did, and NPCs keep their baked skins. The race's skin rows
  (CharSections section 0, every color) name retail's body skin (`<Race><Sex>Skin.blp`, 512 x 512: the client paints at
  512 at its top texture setting): the old skins were paler than the HD head, the body glowing beside it. The head
  (face, ears, neck) keeps its own texture, the right half at 1024 x 1024 (DXT), named in the model: painted into the
  3.3.5a face regions instead, the first build showed the race's old face and hair textures over the new head in game,
  at 128 x 96 texels.
- **Sheaths.** The sheath attachments (back: 26-31, hips: 32/33) come from the slim Night Elf reference; on the HD
  Tauren they sat in the body (hips 0.18 yards inside, back ones at the skin). For `SHEATH_FIT`'s races
  (`fit_sheath`) each is pushed out to about the reference's clearance off the body (mane included; arms, tail,
  loincloth and cape left out): the back ones backwards, the hip ones sideways.
- **Cast points and events.** The converter writes no M2 events, and its `$CSR` / `$CSL` bones sat at the origin under a
  helper bone, so every missile (Arcane Missiles, Frostbolt) left from the character's feet.
  `models/add_character_events.py <HD.m2> <3.3.5a .m2>` (run once on each built model, in place) moves `$CSR` / `$CSL`
  to the hands (the HandRight / HandLeft attachments' parent and rest point) and copies the 3.3.5a model's events
  (`$CSL`, `$CSR`, `$CAH`, `$CST`, footsteps…) onto the matching key bones, offsets scaled by height, timestamps per
  animation stretched to the HD sequences. The Void Elf takes the Blood Elf's.
- **Geosets.** wow.export names meshes by group and position (`Gloves1`, `Ears2`; `GeosetN` by position, so the
  converter tells the body from the flat placeholder quad by its shape); `GEOSETS` gives each its 3.3.5a geoset.
  Retail-only groups a bare character always shows (feet, torso, hands, neck, head) join the body. Submeshes never share
  triangles: the client copies each one's indices into a buffer sized for the skin's, and crashed (writing past it) when
  one mesh was several geosets over the same range; a mesh wanted as several is copied once each. Until an export holds
  the armor geosets (glove cuffs, boot tops, robe skirts), the bare forearms, shins and thighs are always shown (0): on
  401/501/1301 (and copies for the armor ones) a Draenei in boots lost its shins in game. The Tauren's hair comes as
  `Geoset1` (`HAIR_MESHES`): on the hair geoset like the others' (a helm hiding the hair hides it; shown always it
  stood out of every helm), but its tail tuft (triangles on a Tail joint) on 0. The one exported hair is
  geoset 2, which `patch_characters.py` makes every hair style of the race turn on (CharHairGeosets.dbc; the server does
  not read it).
- **Textures** (`Character\\<Race>\\<Sex>\\HD\\`, named in the model): the head and the extras below the hands (Draenei
  tails; there the 3.3.5a face regions are) cut from the body texture (DXT), and every other material's own (hair, eyes,
  horns, beards: one texture each, by material; the eyes' reflection, environment mapped and added, is left out: a white
  spot in game). Facial hair (Facial<A|B|C>: beards, tendrils) is geoset 102/202/302, which `patch_characters.py` makes
  every facial style turn on (CharacterFacialHairStyles.dbc), as with the hair. Until the race's textures are exported,
  the head and hair are the exported look whatever the choices (skin color shows on the body only).
- **Animations**: every sequence Blizzard's 3.3.5a character has, from retail's with the same id and variations (its
  flags from the reference model, `characters/nightelf_*/NightElf*.m2`). Keys a straight line reproduces closely are
  dropped (`TOLERANCE`; retail samples at 30 a second), keys at rest left out: 6 MB a model. Every bone track keeps an
  entry per sequence (empty or not), as Blizzard's: without them the client collapsed the skeleton.
- **Morphs** (`--morph <name>`, `build_patch.py`'s `MORPHS`, displays in `patch_creatures.py`): a retail model as a
  creature, `Creature\\<name>\\<name>.m2` in `patch-4.MPQ`. Creatures are not painted (a morph of a player model showed
  a blank body), so the body's texture (the export's, left half, 1024 x 1024) is named in the model. 90212: the Void
  Elf woman.
- **Weapons and shields** hang on retail's own grip bones (`WeaponR`, `WeaponL` at their origin, animated in every
  sequence to carry the grip to the palm and turn it; the shield on `EXP_L1_Shield1`): carried from the old hand, a
  weapon hung from the bare hand bone with no grip turn.
- **Undead jaws** (their facial piece) are always shown, not a facial hair choice.
- **Attachments and cameras**: the reference model's, each carried from the old joint it hangs from (a key bone, or a
  hand or elbow found from the fingers) to the retail joint of the same name, sized by the head's height. An old
  attachment bone holding a fixed angle (on a global sequence: the sheaths across the back and at the hips) becomes a
  helper bone under that joint holding the angle in every sequence; hung from the joint itself, a sheathed sword lay
  sideways through the head. A point under no key bone stays where it was on the model, sized: the **Base** (spells'
  auras, shields and rings) at the feet (carried from the retail root's pivot, the hips, every aura floated a hip's
  height up); the point over the head (20: stuns, marks) on the new crown. Retail's own attachment table is in
  wow.export's meta JSON (Export Meta Data), not used yet.
- **Helms** are fitted to the new head from the race's own 3.3.5a head (`stock_helms.json`, `--stock-helms`): sized by
  the head's stretch (each axis within `HELM_AXIS_SPREAD` of the median), placed from the face and crown. Measured
  twice, on the whole head and on its skull alone (`CRANIUM`, its upper half: no jaw, chin or nose), the larger fit
  kept: the old Gnome's long nose made its head as long as the new one's whole skull, and hats sat back on the brow.
- **Shoulder pads** are the race's own (`stock_helms.json`'s `shoulders`: each pad's joint, offset, size and turn on
  the 3.3.5a model), by how much wider the new arms are (`arms`: the HD skeletons keep the old width): an Orc's 1.7,
  a Gnome's 0.65. Sized from the Night Elf reference by the head's height they were an Orc's 1.16 and a Gnome
  woman's 0.32. The Blood Elf and Draenei models have no arm key bones: the reference stands in for theirs.
- Preview: `models/render_creature.py` (the body is texture type 1, no file name in the model; it reads palettized BLPs
  only).

What an export needs (wow.export): the model with **all** geosets on and Export Meta Data, as glTF with animations; the
race's textures (`character/<race>/`) as PNG; the ChrCustomization* and TextureFileData tables as CSV.

## Login screen (GlueXML)

`interface/GlueXML/` replaces Blizzard's login-screen files of the same name (the originals can be
extracted from a client with the launcher's `tools/extract-mpq.js`):

- `GlueStrings.lua`: the class panel describes the Hero and Wildcard instead of the Paladin.
- `CharacterCreate.xml` / `.lua`: a retail-style character creation in two steps. **Race:** Alliance
  races down the left, Horde down the right, gender at the top, the Hero card at the bottom and the
  race / Hero details in side panels. **Customize:** appearance options on the right, name and
  "Create Hero" at the bottom.
- Art in `interface/art/` (portrait rings and glows, Hero emblem, divider, vignette) is generated by
  `interface/make_art.py` and packed as `Interface\Glues\Emberforge\*.blp`.

### Emberforge add-ons are always on

The `Emberforge_*` add-ons are part of the game (the server's windows, bars and trackers need them), so players
cannot turn them off, and any that got turned off come back on by themselves:

- `GlueXML/AddonList.lua` (Blizzard's file, the changes marked "Emberforge"): when the character list shows and again
  on Enter World, every `Emberforge_*` add-on is turned on for all characters and the list saved (`AddOns.txt`). In
  the AddOns list their boxes are greyed out ("Required by Emberforge"), and Disable All and the out-of-date dialog
  skip them (the login screen's `DisableAddOn` and `DisableAllAddOns` are wrapped).
- `FrameXML/EmberforgeAddOns.lua` (loaded from `SpellBookFrame.xml`, before any add-on): in game an add-on manager's
  `DisableAddOn` or `DisableAllAddOns` skips them, and if one is found off at login it is turned on and the interface
  reloaded once (it is then on, so this cannot loop; an add-on missing from the folder is left alone).

The check is by name, so a new `Emberforge_*` add-on is covered without changes. `sh interface/tests/run.sh` tests it.

### Login scene: Seat of the Pantheon

`AccountLogin.lua` is Blizzard's file with one change: the background model is
`Interface\Glues\Models\UI_Emberforge\UI_Emberforge.m2`, the Seat of the Pantheon from Antorus.
`models/build_login_scene.py` builds it on every patch build from the wow.export OBJ exports in
`models/pantheon/` (the room WMO plus the throne and waterfall doodads, placed from the
`_ModelPlacementInformation.csv`), a star dome (`interface/login/StarField.png`) and camera 0,
which the login screen looks through. `models/wowexport_scene_to_m2.py` does the conversion:
static and unlit, textures capped at 512px, waterfalls keep their scrolling texture transforms.
The 3.3.5a client draws at most 65535 triangle indices per model and nothing beyond its 1277-yard
draw distance, so the build keeps only what camera 0 can see, drops the smallest slivers until the
scene fits, and centers the star dome on the camera. Moving the camera re-runs all of that.

- Move the camera: edit `CAMERA` (position, target, field of view) and preview it with
  `python3 models/build_login_scene.py out` then
  `python3 models/render_scene.py out/UI_Emberforge.m2 out view.png`. A trial camera can be passed
  instead: `build_login_scene.py out 280,0,5 -89,0,60 1.4`.
- Sky: the star dome (`interface/login/StarField.png` from `make_art.py`: nebula with dust lanes and
  stars) with layers of Argus's Legion skybox textures (`models/pantheon/sky/`, some mirrored, edges
  feathered so they blend into the dome) and a violet glow in front of it, placed by screen
  position in `SKY`, plus a planet (`PLANET`). Keep scene textures at 1024 or less: with a 2048x1024
  dome texture the client dropped the whole scene (black login screen).
- Glows and colors: `GLOW_MODELS` (gem glows at Blizzard's glow doodad spots) and the `*_TINT` /
  `SHEEN` colors in `build_login_scene.py`.
- Lighting (`LIT`, `LIGHTS`): one directional M2 light, set up like the light in Blizzard's own login
  model (`UI_MainMenu_Northrend.m2`); the login screen drew lit materials black under point lights.
- Particles (`PARTICLES`): emitters written field for field like a known-good one from that model
  (its floating glow motes), so only placement, look and rates differ.
- Not included yet: light rays (wow.export does not export particles; the rays need their models).

Check changes offline with `sh interface/tests/run.sh` (anchor order plus a full creation run
against a mocked login API) before testing in game.

The client only loads modified GlueXML with a `Wow.exe` that skips Blizzard's interface signature
check; the Grimfall build in use does (see the launcher's `docs/CLIENT_DISTRIBUTION.md`).

## Resource bars addon

Heroes use every class resource (mana, rage, energy and runes), but the player
frame only shows mana. `AddOns/Emberforge_Resources` adds bars for rage and energy
under the player frame and turns on the rune bar. A bar appears once you know an ability that
uses that resource, or currently have some of it. It also shows the ammo slot (the character
sheet hides it for a Paladin, which has a relic slot) and recolors the Hero class from Paladin pink
to ember orange wherever the UI colors names by class.

Emberforge has no Runic Power: `patch_spells.py` turns every spell costing or giving it into Rage in
`Spell.dbc` (costs, energize and drain effects, power auras, texts), and the addon renames it to Rage
in every UI string left (combat text, errors).

Rune costs are left to the server: `patch_spells.py` clears `RuneCostID` in the client's `Spell.dbc` (every spell
but our own, 393). The client only recharges a real Death Knight's runes for casting, so a Hero's rune spell stayed
refused ("Not enough runes") once its runes were spent, until another rune spell's cast told the client they were
back. The server's copy keeps the costs: it checks and spends the runes, and `hero_runes` shows them on the rune bar.
So the client no longer knows a rune spell's cost: `Emberforge_Resources` (`Runes.lua`) dims its action button
while its runes are not ready (blue, like a spell short of mana; a Death rune stands in for any) and puts its runes on
the tooltip. The costs come from `RuneCosts.lua`, which `patch_spells.py` writes from the client's `SpellRuneCost.dbc`
(in the DBC folder it is given; without it the file is left as it is).

**Combo points**: the client keeps them only for a Rogue or Druid. The server sends a Hero's (`hero_resources.cpp`,
prefix EFCP) and `Emberforge_Resources` (`Combo.lua`) answers `GetComboPoints` with them, so the combo frame by the
target shows them; a finisher (`ComboFinishers.lua`, written by `patch_spells.py` from the finishing-move attribute,
plus our own: Soul Cleave, Spirit Bomb, Rising Sun Kick, Fists of Fury, Spinning Crane Kick) looks unusable while
there are none. The pet frame moves down below the resource bars and runes (outside combat). The dungeon finder
window (it holds the PvP tab) stays shut below level 10, by its key too.

**World chat**: `Emberforge_Resources` (`WorldChat.lua`) joins everyone to the World channel a few seconds after
login and shows it in the main chat window; `/world <message>` talks in it. Both factions share it
(`AllowTwoSide.Interaction.Channel`, docker-compose.yml).

**Publishing to players:** `publish-client.ps1` (on the PC with rclone set up for the CDN) uploads the two patch MPQs
and the `Emberforge_*` addons where they changed, updates the launcher's manifest and raises its version. Purge
Cloudflare's cache after.

It also shows every piece of gear's item level on its tooltip ("Item Level 63" in gold under the name, as from
Cataclysm on), for every class, and the character window's stats Cataclysm style (`StatPanel.lua`): a column on
its right with the average item level of what you wear on top, then two sections whose titles are filters you click
to choose Attributes, Melee, Ranged, Spell or Defenses (Blizzard's own stat lines and tooltips; kept per character),
fixed in size so nothing scrolls, and an arrow at the bottom of the model to hide or show the column. The old stat
area under the model is hidden. `CharacterSkin.lua` makes the Character tab one window around the model and that
column: one border and background, a title bar across the top with the name and the close button at its right end,
a dark inset behind the model (the resistances in a row across its top, the rotation arrows in its bottom left
corner, the weapons centered at its bottom, the character between them), a gold ring around the portrait, and a
frame behind each gear slot edged in its item's quality color; the stats' title bars are rounded gold-edged boxes
like the Classless window's (`Box.lua`), and the tabs (Blizzard's) join the window's bottom edge (the other tabs
keep their own look).

Install: copy the `Emberforge_Resources` folder into the client's `Interface\AddOns\` folder.
The launcher will ship it automatically for players.

## Retextures (patch-enUS-5.MPQ)

`textures/` holds HD retextures of the game's own textures, each PNG at the client path it replaces
(`textures/Tileset/Elwynn/ElwynnGrassBase.png` is `Tileset\Elwynn\ElwynnGrassBase.blp`): for now Elwynn
Forest's 46 ground textures at 1024x1024, with their specular maps (`_s`, specular in the alpha) and cut-out
variants. `build_textures.py` turns them into DXT-compressed BLP2s with every mip level (color and alpha resized
apart: Pillow's RGBA resize blackened the color wherever the specular alpha was 0) (`encode_dxt` in
`models/blp.py`: DXT1 when opaque, DXT5 with the alpha) in an archive of their own, `dist/patch-enUS-5.MPQ`,
installed beside patch-enUS-4.MPQ. Run it only when `textures/` changes: the main patch's rebuilds leave it
alone.

## Stable window

`interface/FrameXML/PetStable.lua` (the 3.3.5a original, patched): the client's `HasPetUI` tells a hunter's pet by
the player's class, and a Hero is a Paladin to it, so the stable took a Hero's tamed beast for a warlock's demon
and showed no pets, no current pet and no slot to buy. It counts a pet using Focus (a tamed beast) as a hunter's.

## Spellbook class tabs

A Hero learns every class's abilities but none of their skill lines, so the client files them all under
General. `interface/FrameXML/SpellBookFrame.lua` and `.xml` (the 3.3.5a originals, patched; packed as
`Interface\FrameXML\`) make the tabs General and one per class the Hero has abilities of (up to 12 tabs: the
frame's 8 and 4 more, closer together), each with its class icon. The spells of the client's tabs are filed by
`EMBERFORGE_SPELL_CLASSES` (spell id -> class), which `interface/spell_classes.py` writes into
`EmberforgeSpellClasses.lua` at build time from SkillLineAbility.dbc (every spell of each class's spec skill
lines) and the Demon Hunter's spells. Being Blizzard's own interface code, the book still casts in combat.
The order of spells within a tab is the client's.

## Classless window addon

`AddOns/Emberforge_Classless` is the Classless window (N, the minimap button or `/classless`): every
class's abilities and talent trees by spec, your build, search, the Tome of Selection's picks and
the Wildcard roll (a reel that lands on each level-up ability or talent). N is bound once per
character if it is free; rebind it under Key Bindings > Emberforge. It is styled like the character
creation screen; its art (`Emberforge_Classless/Art/*.tga`, loaded straight from the addon folder)
comes from `interface/make_classless_art.py`; the Wildcard die is the project's ember cube
(`icons/wildcard-die.png`), which the script also splits into shards and cracks. Demon Hunter and
Monk (not in the client) have their own portraits (`icons/class-demonhunter.jpg`,
`icons/class-monk.png`), also made round by the script. Its data comes from the server
(`src/classless.cpp`). Check changes offline with `cd AddOns/tests && lua5.1 classless_test.lua`,
which plays a session against a mocked WoW API. Install: copy the folder into `Interface\AddOns\`
(the launcher ships `Emberforge_*` addons).

**Roll odds panel** (`Emberforge_Classless/Odds.lua`, for tuning Wildcard; for now shown to everyone): a panel to the
left of the window listing every ability the Hero's next ability roll can give, likeliest first, with its exact
chance and weight; hovering one adds its tooltip and how the weight is made (role x3/x1/x0.5, builds on x1.5, school
x1.1 per known ability up to 3, resource x1.15, utility x0.1). The notes over the list say what shapes the roll (no
role, a Healer's 70% heal-only rolls, the kit floor, the cooldown streak). The server computes it with the roll's
own code (`Wildcard::NextAbilityOdds`: the candidates and weights `GrantRandom` uses, a Healer's two kinds of roll
combined), on `ODDS` (`W0`, `W`, `WE`, see `src/classless.cpp`); the panel asks when it shows and again when
what the Hero knows, their role, level or weapon changes. Not covered: a slotted Skill Card (it comes instead of
the roll), the level 60 capstone roll, and rerolls (the ability being rerolled away counts as gone). "Hide odds" at
the window's top left hides it (kept per character).

## Collections catalogs (`build_collections.py`)

The Collections window's catalogs (see the module README's Collections): every mount (a Mounted aura spell taught by
an item, plus ours in `CUSTOM_SOURCES`), companion pet (a minipet summon taught by an item), heirloom (Quality 7) and
transmog appearance (armor and weapons mod-transmog accepts, Uncommon and up, not Legendary; one entry per slot and
display). It reads the DBCs out of `dist/patch-enUS-4.MPQ` (our custom mounts and items; `mpq_fetch.py`'s reader on
a local file), falling back to the original DBCs for the rest, and `item_template` from the base dump and the
module's db-world SQL. Run it after `build_patch.py` when mounts, pets or gear change:

    python3 build_collections.py [original dbc dir]

It writes `AddOns/Emberforge_Collections/Data.lua` and the load-on-demand
`AddOns/Emberforge_Collections_Looks/DataLooks.lua`. Names and icons the client knows itself (`GetSpellInfo`,
`GetItemIcon`) are not written out.

## Notes
- The base class is Paladin (ID 2). To change it, update `HERO_CLASS` in the script, `@HERO` in
  `hero_class.sql` and the class mask in `worldserver.conf` together.
- The class icon on the character creation screen is still the Paladin one; changing it needs
  edited login-screen (GlueXML) files.

## HD liquids (patch-enUS-6.MPQ)

`hd/make_liquids.py` makes new animated textures for every liquid the client draws (LiquidType.dbc:
`XTextures\river\lake_a`, `fast_a`, `ocean\ocean_h`, `lava\lava`, `slime\slime`, `LavaGreen\lavagreen`,
`LavaOrange\LavaOrange`, frames 1-30) at 512x512, four times the originals' pixels. They are made, not upscaled:
time-periodic Fourier noise (each wave a whole number of times across the tile and around the 30 frames), so every
frame tiles and the loop has no seam; then each texture takes the original's colour and alpha distribution by rank
(`hd/liquid_stats.json`: 256 quantiles each, statistics only), so the engine blends it as before. Lakes and oceans
are made for calm, realistic water instead (the game lays their alpha over its water as light, so the originals'
large patches read as stones): fine wind ripples in a low, even haze and tiny sun glints gathering where the swell
faces the sun, the ocean's ripples running with the wind; fast water is foam scrolling a tile per loop; lava has
dark crust islands in grainy
glow; slime and orange slime are slow ridged swirls. `hd/build_hd.py` writes them to `dist/patch-enUS-6.MPQ`, an
archive of its own (29 MB), published with the others.

`hd/make_waterfalls.py` (in the same archive) remakes Northrend's generic waterfalls' textures
(`World\Expansion02\Doodads\Generic\Waterfalls\`: the falling sheets `WaterCascade_*`, the foam bands
`WaterFoamLoop*`, and `WaterFoamLoop2`, the foam the `_Ripples` models lay over the pool at a fall's foot) for the
reflective water: the originals were grey, low resolution, with dark holes, the pool's foam nearly opaque, and their
models are lit, so over the new water they read as a tan, blotchy mat (Sholazar). Made, not upscaled: tileable noise
(the models scroll them one tile a loop along u): the falls are torn sheets of water, bright crests over dark,
see-through gaps (ribbons across the fall that thicken and thin along it, their ends ragged), the foam bands puffs of
white water, clean white-blue,
512x512; each keeps its original's alpha by row across the flow (`hd/waterfall_stats.json`, 64 values each: the
falls' edges fade where they did); the pool's foam is sparse crests over a clear surface. `--stats <dir>` rebuilds
the profiles from the original BLPs. Painted textures (`hd/art/water/<name>.png`) take the place of the made ones of the same
name, and of the game's: the waterfalls' (`WaterCascade_*`, `WaterFoamLoop*`, `WaterMist_Spiral`, in the waterfalls'
folder) and the Hero's water effects in `Spells\` (`ShockwaveWater1`: the ripple ring, added over the scene, so black
is nothing; `WaterWake3`, `WaterWakeAnim`: the wake); `build_hd.py` encodes them (`painted`). Sholazar Basin's own waterfalls (the `WaterFalls_Set2_*`
models' textures, in Blizzard's `World\Expansion02\Doodads\Scholazar\Waterfalls\`) are painted in
`hd/art/water/scholazar/` (`WaterChop*`, `WaterCascade_*`, `WaterFall_Color*`, `WaterSmooth`; the `_Color` ones are
the masks the models multiply into their sheets); their falls' sheets `WaterChop`, `WaterChop5`, `WaterChopDirty`,
`WaterChopDirty2` are made by `make_waterfalls.py` as torn falling sheets (painted as ripples, they read as a tilted
lake), their shape across the flow from the painted ones. The client's water files to paint, every zone and expansion, come
out with `tools/extract`'s `patterns/water.txt`. Painted water of every zone and expansion sits in `hd/art/water/game/` under the game's own
paths (`<path>.png` replaces `<path>.blp`): falls, foam, sprays, drops, ripples and streams; not the models' fade masks
(left as Blizzard made them), nor textures many spells and creatures share (glows, dust), nor the stone, statues and
props the water models also use.

## Reflective water (patch-enUS-7.MPQ)

The client ships a full procedural water shader it never uses (`psLiquidProcWater` / `vsLiquidProcWater`,
`Liquid::CMaterialProcWater`: two scrolling normal maps, Fresnel, a specular sun highlight, reflections, the game's
fog); only LiquidType 100, "Basic Procedural Water", asks for it, and its textures were never shipped.
`hd/make_procwater.py` moves every water and ocean liquid type onto that material (LiquidType 100's fields 14-44)
and makes its textures: `XTextures\procWater\basicWaterHeightTex_<0-30>.blp` (looping wave normal maps, in
red/green and again in alpha/blue, as the shader reads them) and `basicReflectionMap.blp` (a sky over a horizon).
Whether the client feeds the shader all it needs shows only in game: try it by putting the archive in Data\enUS\,
undo it by deleting it. `publish-client.ps1` leaves it out until it is known to work.

How the client drives it (read from Wow.exe, `Liquid::CMaterialProcWater`): the liquid's texture slots bind 0 and 1
to the reflection cube maps, 4 to the engine's depth texture (the water's colour and opacity by depth, from the
zone's light), 5 to the specular mask (its alpha, times 4) and 2 and 3 to the wave normal maps; its floats from field
23 are the scroll speeds and angles and, from float 11, the pixel shader's c10 (normal fade, refraction ratio,
reflection share) and c11 (edge opacity, specular share). So slot 5 gets its own glittering specular mask
(`basicSpecMask_<0-30>.blp`, a string added to LiquidType.dbc) and the edge opacity is 0.12. The reflection map is a
real cube map, as the client keeps them (`TILESET\\Terrain Cube Maps`: a strip of six square faces, the four sides,
the top, the bottom; a flat image came out black, so the water reflected nothing): a hazy teal-grey sky, darker
than a sky looks, as water mirrors it (a pale one made the water milky), with faint clouds, paler at the horizon and
a soft tone below it (tilted waves look there: black beside the sky read as camouflage). Slot 0, the refraction cube
added to the water's own colour, is its own near-black teal map (`basicRefractionMap.blp`; sharing the sky's washed
the water out). `models/blp.py` encodes cube strips (width six times a power-of-two height).

Its own shader: tuning settings could not give the water shape, as the game's shader divided its view vector by the
horizontal distance only, so looking down its Fresnel saturated: no reflection and no change across the waves (flat
glass). `hd/psLiquidProcWater.asm` replaces it (`Shaders\Pixel\ps_3_0\psLiquidProcWater.bls`, same inputs and constants;
`hd/d3d9asm.py` assembles it and rebuilds the game's own shader byte for byte): a real Fresnel ((1 - cos)^4, the
reflection's share 0.08 looking down to 0.88 at a glance), the water's colour lit by the waves (faces turned to the eye
glow, light through the wave; faces turned away darker), reflections kept above the horizon (a crest's back face
mirrored the dark below: specks), the wave maps read 5 and 3.5 times larger (at the game's scale they were a yard
across: marbling), no refraction cube, the sky picture tinted by the hour's fog colour (a fixed daytime sky made night
water glow pale), the waves' light subtle (stronger read as marble). Deep water is opaque (its opacity ramps to 1 from
0.6 to 0.85) and signed for the water reflections (below): the lowest bit of red, green and blue is 1, 0, 1 where x + y
is even and 0, 1, 0 where odd (vPos). The wave maps are a wind sea, as ocean renderers make one (`ocean_slopes`: a
spectrum travelling downwind at deep water's speeds, choppy, so crests come sharp and troughs broad; round noise blobs
read as anything but water), and their second coordinates cross the first (floats 4-7, the angles, were all 0).

## Seething Grotto (map 725)

`build_seething_grotto.py` makes a map of its own from eastern Elwynn Forest: Azeroth's tiles 33-35 x 48-50 (Stone
Cairn Lake, Eastvale Logging Camp, the Tower of Azora, Brackwell Pumpkin Patch, Ridgepoint Tower, the river down to
the Duskwood and Redridge borders) copied under the same X_Y as `World\Maps\SeethingGrotto\SeethingGrotto_X_Y.adt`,
with a WDT listing them and a WDL holding only their far-off ground. It writes `maps/World/Maps/SeethingGrotto/`,
which `build_patch.py` packs into patch-6. The originals are fetched from the client's MPQs on the CDN into
`.cache/azeroth/` (gitignored) the first time. `adt.py` reads and writes the tiles (packed again unchanged, a tile
comes out byte for byte the same).

East of Ridgepoint Tower, where the ground runs flat up to the rocky knoll of Three Corners, it builds a small
deserted hollow, badly withered, for a raid's entrance:
- **Ground:** inside a ragged circle (full to 62 yards from its middle, gone by 120, the edge pushed about by noise)
  Elwynn's grass gives way to Eastern Plaguelands' dead grass with patches of Deadwind Pass's dirt. Rock stays rock.
  A dirt track runs to the gate, and the ground cracks green near it (Felwood's GreenCracks). Vertex shading darkens
  it brown-grey, sickly green by the gate. The grass clutter and baked shadows go. A chunk takes 4 textures at most,
  so where the blight's two would make 5 or 6, the weakest goes to a kept texture of its kind (grass to grass, dirt to
  dirt).
- **The gate:** the Blasted Lands' broken gate arch on its two pillars, at the knoll's west foot, facing west, with
  an instance portal's green swirl in it and broken walls running into the rock either side, on ground levelled for
  it (20 yards round, blended out to 36). A green fog and slime pools sit by it.
- **About it:** Elwynn's living trees in the blight turn to dead ones where they stood (Deadwind Pass, Blasted Lands,
  Stranglethorn and Duskwood's), its bushes thin out and its butterflies and birds go. More dead trees, stumps and
  fallen logs are scattered clear of the track. There is a ruined cottage with its chimney and a hanging tree, six
  graves and a monument, standing stones along the track, bones round the gate, skeletons along the track and a
  long-dead cow. The deserted camp already there (crates, barrels, a chair, a lantern, a sword) stays.

Every random choice is seeded, so a rebuild gives the same tiles. The zone is "Seething Grotto" (AreaTable 4988,
`patch_areas.py`) and the hollow is "The Withering" (4989, Deadwind Pass's ambience and music). Map.dbc's row and
two lights come from `hd/make_atmosphere.py` (patch-enUS-8): Elwynn's sky over the whole map and Deadwind Pass's over
the hollow. The server's side is `titan_seething_grotto.sql` (map_dbc, areatable_dbc, `.tele SeethingGrotto`), plus
maps, vmaps and mmaps extracted for map 725 from a client with the patch. Noggit opens the map once the client has
the Map.dbc row. Hand edits made there replace this script's output: keep them in `maps/` and stop running the
script, as was done with the Northshire tile.

The minimap: render the tiles in Noggit (its minimap renderer), and put the images in
`minimap/<World>/mapX_Y.png` or `.blp` (e.g. `minimap/Azeroth/map31_49.blp`; 256 x 256, a PNG is converted).
The client finds a tile through `textures\Minimap\md5translate.trs` (read once from the CDN, cached in `.cache`),
which points many ocean tiles, across every map, at one shared file. So `build_patch.py` puts each of ours into
patch-6 under the md5 of its own data and ships the client's list with those lines changed, adding tiles it never
had. Today: all of Azeroth (Eastern Kingdoms), 752 tiles; 30_42 (Dun Morogh) keeps Blizzard's picture until a clean
render of it comes back from Noggit.

### Tiles saved in Noggit: run `restore_unique_ids.py`

Noggit renumbers every placed model and building when it saves a tile. A building spanning tiles (Stormwind's city,
the abbey, bridges) is placed in each under one ID and drawn once; with a new ID the client draws a second copy, and
the two fight: in Stormwind every doodad, NPC and player blinked in and out (Syrei's Noggit tile Azeroth_32_48 placed
the city as 160302, not 10047). After copying a Noggit-saved Azeroth tile into `maps/World/Maps/Azeroth/`, run
`python3 restore_unique_ids.py`: each placement still where Blizzard's tile has it gets its ID back, each added one
an ID from 0x7E000000 up (no Blizzard tile uses those). Only the IDs change.

Kalimdor tiles (`maps/World/Maps/Kalimdor/`) are handled the same way. A placement moved less than 30 yards keeps its
ID (the Goldshire inn, moved two yards, is one building across Azeroth_31_49 and 32_49, not two), each tile numbers
its added placements in its own block of 4096, and an added building Noggit wrote into several tiles gets one ID.
`build_patch.py` packs every tile under `maps/` into patch-6.

### Then `audit_spawns.py`: the spawns on those tiles

Creatures, game objects, waypoints and patrol points are positions in the world database: they stay put when the ground
under them is raised or a building is moved. `python3 audit_spawns.py` reads them as the server loads them (base dump,
merged and pending updates, this module's SQL) and compares Blizzard's ground under each with the edited tile's:

- on the ground, ground moved: its height follows (Valley of Trials' new hill lifts boars by 24 yards);
- in or around a building that was moved (no turn): it moves with the building (Goldshire's smithy, 9 yards, with
  Smith Argus and the Steeles; the inn, Remen Marcot in its cellar);
- inside a new building or on a new solid doodad (its footprint from the M2's collision box, read from the CDN and
  cached in `.cache/m2_bounds.json`): moved to the nearest open ground within 60 yards (on the tile, not steep,
  clear of every building and solid doodad), as far above the ground as it was. Blocked spawns within 5 yards of
  each other move as one, and so does whatever stands on one (an NPC on its pedestal). A holiday's spawns in a new
  building take that holiday's spawns within 8 yards along (Goldshire's Midsummer bonfire, pavilion and Flame
  Warden, 21 yards out of the new farmhouse); a group with no room moves one by one;
- over a new hole, under raised ground, or on a floor of a building taken away: listed in `.cache/audit_spawns.md`
  to fix by hand in game (none today).

The fixes go to `../data/sql/db-world/titan_terrain_spawns.sql` (regenerated whole: run it again after every save of
the tiles). This module's own spawns are listed in the report instead, to correct in their own SQL file. Spawns already
standing on the new ground are left alone. The server needs the maps, vmaps and mmaps of these tiles extracted again
from a client with the patch, or it still walks Blizzard's ground.

## Atmosphere and water light (patch-enUS-8.MPQ)

`hd/make_atmosphere.py` rewrites the client's lighting tables (every zone, every hour):
- the Firepit's own map (760, "The Firepit"): Map.dbc row copied from Trial of the Champion's (650: its Directory,
  so its terrain), MapDifficulty rows copied from 650's, a LoadingScreens row and `LoadScreenFirepit(Wide).blp` from
  `icons/ui/FirepitBackground.png`, and a Light for the whole map (position 0) with its own LightParams (from
  Trial of the Champion's 836, no skybox): warm ambient and diffuse light, an ember fog from near, a red sky. The
  server's side: `titan_firepit.sql` and the `ac-firepit-map` service (the README's **The Firepit**).
- Seething Grotto's map (725): its Map.dbc row (Azeroth's, under its own Directory and name) and two Lights, Elwynn's
  sky over the whole map and Deadwind Pass's over the withered raid entrance (the README's **Seething Grotto**).
- **Atmosphere**: outdoor fog (LightFloatBand band 0, longer than 83 yards) ends at 72% of its distance and starts
  0.15 sooner (band 1), so the distance hazes into each zone's fog and sky colour. Indoors keep theirs.
- **Water opacity**: LightParams' shallow water opacity times 0.95 (lakes and oceans; at 0.7 a pale canal floor shone
  through and the water read as glass).
- **Colour-matched water**: each zone's water colours (LightIntBand 14-17) take 25% clear sea teal (dimmed with the
  zone's own water at night) and 15% (shallows) or 10% (deep) of that zone's sky at the same hour (the horizon, band
  6, and the lower sky, band 5).

## Emberforge Engine (`engine/`)

Our own lighting engine, replacing ReShade: the ReShade effects only saw the finished picture and a depth buffer
ReShade guessed at, so they guessed where the water is, whether the world is on screen and how the camera sits,
unstably (stale depth burned into occlusion, the sky taken for water). The engine is the game's `d3d9.dll`
(`dist/Emberforge-d3d9.dll`; with Lighting on the launcher copies it into the game folder as `d3d9.dll`, and removes it
when off): it loads Windows' real one and hands the game a device of its own that passes every call on, so it sees all
the game draws. The game makes a *pure* device, which answers no questions about its state, so the engine keeps its
own copy of everything the game sets (render targets, depth, render states, shaders fingerprinted when created,
textures, shader constants, viewport, transforms), starting from Direct3D's defaults.

- `engine/build.sh` builds it with MinGW-w64 (`g++-mingw-w64-i686`); `tools/gen_forward.py` generates the
  pass-through classes (`src/forward.h`) from MinGW's `d3d9.h`, and the water shaders' fingerprints (FNV-1a of
  `hd/psLiquidProcWater*.asm`'s bytecode) go into `src/known_shaders.h`. Dear ImGui (`third_party/imgui`, MIT) draws
  its panel.
- Home opens its panel for Game Masters only: as one logs in, the server sends opcode 0x519 (`titan_engine_panel`,
  src/titan_commands.cpp; the engine listens in `suite.cpp`). Players get the looks locked in as the engine's
  defaults and Home does nothing; a Game Master's panel shows what it sees each frame, every look on a slider (*Save*
  keeps them in `Emberforge.ini` in the game's folder, read once the server says they are a Game Master), and under Diagnostics *Capture one frame*, which writes every draw of the next frame
  (targets, depth, blend and depth states, shader fingerprints, textures, viewport, the first 16 vertex shader
  constants or the fixed-function matrices; the water's pixel constants) to `Emberforge_capture.txt`.
  `Emberforge.log` notes start-up, the engine's resources and the first water draw.
- **Macro targets for ground spells** (`src/macros.cpp`): `/cast [@cursor] Blizzard`, `/cast [@player] ...` (or
  `@self`), `/cast [@target] ...` and any other unit (`@focus`, `@mouseover`, `@party1`) place a ground spell at once,
  with no click. The 3.3.5 client ignores a macro's unit for a ground spell and refuses `cursor` outright, so the
  engine wraps CastSpellByName (Wow.exe 0x540310, every `/cast` ends there): it casts as without the unit, and if the
  client then waits for a ground click, it gives it one (Spell_C_HandleTerrainClick, 0x80C340) at the unit's feet or
  where the mouse points (the world frame's mouse ray, cast afresh first: the client casts it only when a mouse
  button goes down, 0x4FA570; tested against the ground with the game's own line test).
  Nowhere to put it (the sky, no such unit): the targeting circle stays for a click.
- **Emberforge FX** (`AddOns/Emberforge_FX`: Interface Options, AddOns, Emberforge FX; or `/effx`): a player's own
  choices over the locked looks: the engine, the water, the atmosphere and the lights on or off, and strengths of
  0-200% (wave height, ripple rings, bloom, haze, the night's darkness, the colour grade, the vignette, contact
  shadows, light strength; 100% as locked in), kept for the account. The engine cannot hear an addon: the addon
  whispers them to the player themself (prefix EFFX, `key=value` pairs), the server sends them straight back on
  opcode 0x517 (`titan_engine_prefs`, src/titan_commands.cpp), and the engine (`suite.cpp` OnPrefs, engine.cpp
  `ApplyPrefs`) lays them over the locked looks at once. A Game Master's panel ignores them.
- Every engine pass draws with its own `vs_3_0` pass-through vertex shader (clip-space quad): Direct3D 9 defines
  `ps_3_0` only beside `vs_3_0`, and only NVIDIA's driver also ran it after fixed-function, pre-transformed vertices;
  on AMD and Intel the passes (the water's depth copy included) drew nothing or garbage before engine 0.23.
- The game's multisampling (Video options, `gxMultisample`) is turned off as its device is made or reset: a
  multisampled depth buffer cannot be read in Direct3D 9, so with it on (8x is common on AMD cards) the water's
  depth and the whole atmosphere were off (`readable depth off (anti-aliasing)` in `Emberforge.log`). The panel's
  *Keep the game's anti-aliasing* (`keep_antialiasing` in `Emberforge.ini`) keeps it, without those effects.
- What a capture showed (1920x1080, Stormwind): 4 shadow cascades first (2048² targets), then the world straight into
  the back buffer, its depth range 0-0.94 (the sky at 1, drawn by fixed function), the water (pixel shader `f04dff60`,
  Blizzard's: cube maps in s0/s1, blended, no depth write), particles, and the UI from the first draw with the depth
  test off (`ZFUNC` always). The water's vertex shader holds the camera: the projection in c0-c3 (infinite, near plane
  0.2001) and the view in c5-c8.
- **Water.** The game's depth buffer (the automatic one) is swapped for an `INTZ` texture of the same size, which a
  shader can read. At the frame's first water draw the engine copies the scene drawn so far (no water in it yet) and
  turns the depth into distances in yards (`src/distance.hlsl`, into an R32F texture), then draws every water draw
  with its own pixel shader (`src/water.hlsl`) in place of the game's, with the game's inputs (world position, fog,
  sky cube, the zone's water colour, its wave map) plus the copies in s12/s13 and the camera and sliders in c12-c24.
  The water is drawn opaque over the copy: the bottom shows through shallow water and fades into the water's colour
  (graded: tint, hue, saturation, brightness) as it deepens (murkiness); even shallow water tints the bottom toward its
  own hue and keeps some of its reflection (*Shallow water*: a sunlit pool a foot deep read as ground);
  rings form where the water meets what stands in it (rocks, shores, a Hero's legs): where the bottom rises steeply
  to the surface (its height straight down, over its slope from the screen's derivatives: a flat shallow pool stays
  calm), thin bright lines drift outward from the contact, catching the sky and the sun (*Rings*: strength, spacing,
  speed, reach);
  waterfalls, their foam and spray are drawn before the water, blended and without depth, so the scene is also copied
  as those see-through draws begin (the first after the last draw that wrote depth, on frames after one with water):
  the water shows the bottom from that copy and lays what they added on top of itself (`B - A` and its estimated
  opacity), so the foam sits on the water instead of sinking under it (Sholazar's waterfalls); waves of the panel's size, height, speed and
  wind direction move over the world position, with the game's wave map as finer texture; the Fresnel mirrors the sky
  (in the hour's fog colour) and the city, found by marching the reflected ray through the distances and bent by the
  waves; the sun glints in the game's highlight colour. The water is recognised by its shader's declarations (cube
  maps in s0/s1, 2D maps in s2-s5, the fog), or, whatever else its code holds, by a shader reading cube maps in s0 and
  s1 drawn with cube maps bound there. Stormwind's canals are WMO Water (LiquidType 13, material 1: the animated
  `lake_a` textures, its glint mask in s3) drawn with a **ps_2_0** procedural-water shader (`f04dff60`) beside a
  vs_3_0 vertex shader: the reason the `hd/` ps_3_0 water never showed there. The engine's ps_3_0 shader pairs with
  that vertex shader, and reads none of the game's pixel constants (the 2.0 shader's differ): the fog colour comes
  from `D3DRS_FOGCOLOR` (the 2.0 water is fogged by fixed function), the sun from the panel.
  The first water draw's shaders go to `Emberforge_water_ps.bin` / `_vs.bin` and their declarations to the
  log. Without a readable depth (anti-aliasing on, or no `INTZ`) the water is drawn by the
  engine's shader blended, with the sky alone in it. Everything the copy pass changes is put back from the engine's
  own record of the game's state (vertex declaration, stream 0, samplers and render states included).
- **Atmosphere** (`src/atmosphere.hlsl`; off by default for now, issues left: *Engine atmosphere* in the panel turns
  it on): once the world is drawn (the first draw into the back
  buffer with the depth test off after world draws: the interface), the engine copies the scene and its distances
  and draws over the world; the interface is drawn after, untouched. Nothing follows the sun or the moon: every
  pixel is treated alike, so the look is the same whichever way the camera turns.
  - **Night** comes from the brightness of the game's haze colour (taken from opaque fogged draws: the sky dome; the
    game sets it by zone and hour), day above *Day above*, full night below *Full night below*, eased over a couple
    of seconds (or set by hand). By night the dark gets darker and colder (*Night's darkness*, colour loss, blue);
    what is brighter than *Lights kept* (lamps, windows, fire, spells) keeps its light.
  - **Bloom**: what shines past a soft threshold (lower by night; the sky counts less) at half the screen, averaged
    down to a 32nd (13 taps each) and back up (each level plus the smaller one spread over it); added over the
    world.
  - **The lights' spill**: the three widest levels fall on the ground and walls about each light, in their colour
    (*Lights on the paths*): lamps light the road about them. They also glow through the haze (*halos*): the
    volumetric light.
  - **Haze** by distance (past its start) and, the camera known (the terrain's and buildings' vertex shaders: view in
    c0-c3, projection in c4-c7; the sky dome's rotation on frames without them; engine 0.33: the view most of the
    frame's draws used, since a model's draw can pass for it with its own placement, and taking the last one made the
    haze jump as the camera moved), by height and in drifting wisps (averaged at three points along the ray and gone
    by 400 yards, so the far haze stays even as the camera turns);
    in the game's haze colour (or an own one), dimmer by night. Day and night have their own density, start, most
    cover and height falloff (mixed by the night amount): by day thick and close (the sunlit air brighter, the light
    behind it glowing through), by night thinner.
  - **Colour grade**: a day tint and a night tint (mixed by the night), saturation, contrast, exposure, a soft
    shoulder for the highlights the light added, a vignette.
  - **Point lights** (up to 8 a frame): each lights the surfaces within its reach (normals from the depth, by
    distance and facing) and glows in the air along the view ray (the closed-form integral of 1 / distance squared:
    a volumetric halo), brighter by night. Street lamps become lights once a capture beside one shows their draw
    (the capture now writes every vertex constant that changed, where the models' bones are, and each managed
    texture's fingerprint); the panel's test light stands ahead of the camera meanwhile.
  - **Ambient occlusion**: 12 points on a turning spiral within a radius (yards) around each surface point, from
    the depth and its normal: corners, doorways, the ground under eaves and along walls darken (less by night).
  - **By day**: the night's mood, milder (*Day's shade*: the shade darker and cool, what the sun lights kept
    bright); warm highlights and cool shadows, and the haze a little brighter (sunlit air). The day's and the
    night's settings are mixed by the night amount.
  - **The scene's lamps**: what shines on screen past a threshold (lower by night: lamps, windows, fire, spells) AND
    stands out from what is about it (2.5 times the mean of the 3 x 3 cells around it): a roof or wall lit by the
    moon or by a lamp is about as bright as its surroundings and lights nothing itself (it did: lit roofs glared
    blue). In 64-pixel cells, every pixel read (32 x 32 filtered taps: a sparse grid caught a small lamp or missed it
    as the camera moved, and its light flickered): its light (Emit, faded out near the screen's edges), and where it
    is (Where: its brightness-weighted centre, and the nearest surface right about the glowing pixels, 6, 16 and 32
    pixels out: a lamp's glass is drawn without depth, so its own pixels hold what is behind it; its frame and post
    are the nearest). At a quarter of the screen each surface point gathers the light of the cells within 6 of it,
    each faded by its distance on screen (no lamp pops in or out at the window's edge), by distance within a reach
    and by how it faces each, a lamp's light scaled by its distance squared within 0.25-4 (one far off covers fewer
    pixels; a far bright speck is no floodlight), summed under a soft limit (many lamps together, or one near, never
    blind). What already shines takes little more of the lamps' and the spill's light. The ambient occlusion and
    the gather use the same pattern at every pixel (a per-pixel turn showed as diagonal lines). The calmer defaults
    (engine 0.23) have new keys, so a saved `Emberforge.ini` does not bring back the old glare.
  Every part is a slider in the panel's Atmosphere section; *Compare* leaves the left half of the screen untouched;
  *Show* draws one part alone (bloom, haze, the night's darkening, the spill, the point lights, the occlusion). Its settings' keys are `atmosphere_*` and `light*` in `Emberforge.ini`.
- **Experimental lighting** (engine 0.31; Game Masters only, work in progress): `.efex` (or
  `.emberforgeexperimental`, `.efex off`) on a Game Master toggles it for the account until the server restarts
  (re-sent at each login); the server sends opcode 0x513 (src/titan_commands.cpp, `EmberforgeExperimental`) and the
  engine (`suite.cpp` OnExperimental) runs it only while the account is also a Game Master. It turns the atmosphere
  on with its own profile (warmer day tint, more ground haze, mist) and adds what the plain atmosphere lacks, the
  sun:
  - **Finding the sun**: the sky (distance 1) in 64 x 36 cells (mean brightness, sky share), then 8 x 6 blocks
    weighted by brightness to the 12th power; their centroid is the sun on screen and the peak its strength
    (none below 0.62). Eased from frame to frame (*Follow*, *Fade*), frame-rate independent.
  - **Light shafts**: at a quarter of the screen, 40 steps from each pixel toward the sun, gathering the sky brighter
    than a threshold with decay: rays through trees and between buildings (god rays), fading as the sun leaves the
    screen.
  - **Sunward light**: the haze glows warmer and brighter toward the sun (a scattering phase: backlit dust).
  - **Grade**: vibrance and a filmic S-curve before the shoulder.
  - **The zone's fog** (engine 0.32): the server sends each zone's fog with the packet (src/titan_commands.cpp,
    `kZoneFogs`: its colour, how much the haze takes it, its thickness, how low it hangs, its wisps): Ashenvale and
    Feralas deep green, Swamp of Sorrows and Dustwallow Marsh low and teal, Duskwood grey-green gloom, the deserts
    sand, Orgrimmar a warm haze; unlisted zones keep the plain haze. The colour is kept as bright as the game's own
    haze at that hour (night stays dark), and blends over 3 seconds as the zone changes. The panel's *Own fog for
    this zone* tunes it live and *Write it to the log* writes the table line for it.
  - **Weather**: the server watches the weather each client is told (`SMSG_WEATHER`: the game's rolls by zone,
    `.wchange`) and sends it on (checked each second); `.efex weather <clear|fog|rain|snow|sand|storm> [1-100]`
    previews one on your own client (`.efex weather zone` follows the zone again), as does the panel's *Preview*.
    The game still draws its own rain and snow; the engine adds the rest. **Fog**: the haze thick, close, tall and
    pale. **Rain**: the haze greyer and closer, the ground darker and richer as it wets (over 20 seconds; it dries
    over 90), upward faces taking a sheen of the sky at a glancing angle, puddles on the flattest ground (in the
    world, so they stay put) mirroring the sky and the lights and rippling, thin falling streaks in two depths.
    **Snow**: the haze whiter, snow settling on what faces up in drifts (over 90 seconds; it melts over 3
    minutes). **Sandstorm**: the haze turned to fast blowing sand, close and thick. **Storm**: rain with lightning
    every 5-18 seconds (a flash and an echo). Clouds dim the sun's shafts, its warmth and the vibrance.
  - **Indoors** (engine 0.34): the engine reads night from the game's haze colour, and a dungeon's or a cave's haze
    is dark (Blackrock Mountain's near black), so dungeons were darkened as deep night on top of their own dark.
    The server now also sends whether the player is indoors (an instance, or under a roof or in a cave:
    `WorldObject::IsOutdoors`), and indoors the night's darkening is off, the haze thinner (*Haze indoors*), no
    wisps or sun, the exposure a little up and the dark lifted (*Lift the dark*: a curve on the brightness that
    opens the shadows and keeps the lights), eased over a second. Keys `indoor_*`.
  - **Night by the clock** (engine 0.35): the haze's brightness misread zones whose night haze is pale (Elwynn by
    night drew the thick, sunlit day haze over a darkened world: a flat grey veil). The server sends the client's
    time of day with the packet (as it last told it, `SMSG_LOGIN_SETTIMESPEED`: at login or `.daytime`), the
    engine runs its own clock from it, and the night is full from 21:30 to 4:30, coming over the two hours
    before and going over the two after (none indoors). The panel shows the clock and both readings; *Night by
    the haze's brightness* off still sets it by hand.
  Its sliders are in the panel's *Experimental lighting (.efex)* section (keys `experimental_*` and `weather_*` in
  `Emberforge.ini`; `indoor_*` too); *Show: Experimental* draws the shafts and sunward light alone, the sun marked red, and *Show:
  puddles, wet, snow* the weather's masks.
- The shaders are compiled ahead (`src/shaders.h`, committed) by `tools/compile_shaders.sh` with Microsoft's
  `d3dcompiler_47.dll` under Wine (any 64-bit copy, e.g. an Electron app's: Wine's own compiler cannot build shader
  model 3): `D3DCOMPILER=/path/to/d3dcompiler_47.dll sh build.sh`. Without one at hand, the PyQt5-Qt5 Windows wheel carries one
  (`pip download --no-deps --only-binary=:all: --platform win_amd64 PyQt5-Qt5==5.15.2`, unzip `*d3dcompiler_47.dll`):
  an older compiler (6.3), so take only the shader you changed from its output and keep the others' committed bytes. Players need no compiler. Wine 9 needs
  `$XDG_RUNTIME_DIR` (`/run/user/<uid>`) to exist; without it every Wine program aborts (`free(): invalid pointer`).
- Tested under Wine (Linux players run it so) with a scene shaped like the game's (pure device, automatic D24X8 depth,
  depth range 0-0.94, the water shader from `hd/`, a wall behind the water): the wall is mirrored and bent by the
  waves, the floor shows through, the draws after the water are unchanged, and a device reset keeps it working.

The ReShade effects below are no longer shipped (kept as the reference for the engine's).

## Volumetric lighting (`reshade/`)

**Emberforge Volumetrics** (`reshade/Shaders/Emberforge_Volumetrics.fx`): light shafts and atmospheric fog, a
ReShade effect over the client's Direct3D 9 picture (the client draws its world itself, so this is a screen-space
layer):

1. **Sky**: the bright sky (pixels at the far plane, brighter than *Sky brightness threshold*), at an eighth of the
   screen.
2. **Sun**: where that light gathers (weighted to its hot spot), how much of it shows (by the brightest sky: none at
   night, indoors or looking away) and the sky's colour, eased over about a third of a second.
3. **Light shafts**: the sky's light smeared toward the sun at half resolution (56 samples), so it streams around
   trees, roofs and mountains in front of it.
4. **Volumetric fog**: from the depth buffer, exponential with distance, in the sky's colour and brighter toward the
   sun and where the shafts cross it (light scattered in the air); thicker low, below the eye line, and broken into
   slow drifting wisps (three octaves of 3D noise in view space, with time). Never on the sky; without depth access it
   turns itself off rather than fog the screen.

More effects, in this order around it (`ReShadePreset.ini`):
- **Emberforge Water** (`Emberforge_Water.fx`), first: the water drawn by ReShade, every part of its look on a slider
  (colour: hue, saturation, brightness, a tint; waves: size, height, speed, wind direction, spread, small ripples,
  shading, light direction; reflections: at a glance and looking down, brightness, distortion, sky; sparkle; field of
  view). While Lighting is on, the launcher copies `Water-ReShade.MPQ` in as `patch-enUS-9.MPQ` (and deletes it when
  off: without ReShade it shows as a checkerboard): a variant of the water shader (`hd/psLiquidProcWater_data.asm`,
  spliced over the main one's tail) whose water, all of it made opaque, hands over, in a checkerboard (vPos), the
  water's own colour (even pixels, lowest bits of red, green, blue 1, 0, 1) and its world position modulo 128 yards in
  eighths (odd pixels: red and green the top 8 bits, blue bits 1-2 and 3-4 the low 2, bit 5 a check (red + green odd),
  bits 0 and 6 are 0, bit 7 is 1; a flat colour can never be both, and a sky's blues passed fewer tag bits by chance:
  red specks). The effect decodes both (water: all 9 of a pixel's 3x3 fit, in either phase, and two of its four
  neighbours are water; its edge pixels too), fills pixels drawn over (6 of 8 around), draws waves from the world
  position (so they stay put as the camera moves; wave numbers whole turns per 128 yards), grades the colour, mirrors
  the city by a ray marched through the depth buffer (bent by the waves, the sky's own colour where it finds nothing)
  and adds sparkle. First, as every later effect changes the colours; the game's Full Screen Glow repaints every pixel,
  so the launcher turns it off (`ffxGlow 0`) while Lighting is on. *Show the water it found* tints the water red.
- **Emberforge Ambient Occlusion** (`Emberforge_AO.fx`): soft contact shadows in creases, corners and under
  objects, from the depth buffer at half resolution (12 samples on a turning spiral, a depth-aware blur), fading out
  with distance; never on the sky.
- **Emberforge Light Sources** (`Emberforge_Lights.fx`), after the occlusion: lanterns, torches, campfires and lit
  windows light what is around them. Emitters: what is bright and fire-coloured, averaged over 8x8 pixels (so text and
  sparks do not count), at an eighth of the screen; each pixel (at half) gathers them on a 9x9 grid spanning the
  light's reach, by 3D distance from the depth buffer and whether its surface faces them; the light multiplies the
  surface's colour, plus a little glow in the air, flickering, dimmer by day. Settings: intensity, reach, glow, tint,
  day dimming, flicker, threshold, warm lights only, *Show the light only*.
- **Emberforge Bloom & Grade** (`Emberforge_Bloom.fx`), last: glow around bright light over three sizes (screen
  blended, no clipping), then sharpening (contrast-adaptive), vibrance, a gentle S-curve, warmth and a light vignette.

Only the world: ReShade sees one finished picture (the world, loading, login and character screens, the world map,
videos). Only while the world is on screen does the `Emberforge_Lighting` addon (on WorldFrame, so Alt+Z keeps it)
draw two 4x4 near-black blocks in the top-left corner, (2, 1, 3) and (1, 3, 2) out of 255; every effect runs only
while it finds them and leaves those pixels as they are (`reshade/Shaders/Emberforge.fxh`). The map is why: its
depth is the world behind it, and occlusion "burned" it. The game's own interface over the world (bars, chat) is in
the same picture and still gets the colour grade.

Their settings (Home in game: ReShade's window): water and light sources (above), shafts (intensity, length, sky
threshold), fog (density, start, strength, sun glow, drifting mist, low-lying, shafts in the fog), occlusion (strength,
radius, fade distance), bloom (intensity, threshold) and grade (sharpen, vibrance, contrast, warmth, vignette). The UI
is drawn into the same picture, so the effects touch it a little.

The client ships **ReShade 6.8.0** (`ReShade32.dll`, from the official installer at reshade.me,
`ReShade_Setup_6.8.0.exe` SHA-256 `207aea16205fbf952bc8fe1879966672454cf04002e7ad34237c7990a5b3c0b4`; BSD-3-Clause,
`ReShade-LICENSE.md`),
`ReShade.fxh` (CC0), and its settings as `ReShade.default.ini` / `ReShadePreset.default.ini`: WoW's depth is not
reversed, depth copied before clears, the tutorial skipped, Home opens the window, Scroll Lock turns the effects off
and on. The launcher's **Lighting: On/Off** puts ReShade in as `d3d9.dll` when the game starts (or takes it out; a
`d3d9.dll` that is not ReShade stays), and copies the default settings once.

To check the shader, ReShade's own compiler (`tools/fxc.cpp` in crosire/reshade) builds on Linux from its effect
sources; it compiles for Shader Model 3 (Direct3D 9) and GLSL without errors.
