# Assets: models, textures, sounds

Assets are `.mwm` models, `.dds`/`.png` textures and `.wav`/`.xwm` sounds. `.sbc` and `.cs` are not assets. Main
source: [wiki: Assets](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Assets). Getting a model out of
Blender is in [model-pipeline.md](model-pipeline.md).

## How assets are referenced

- **Nothing loads on its own.** An asset is used only when a definition, a model or a script references it. Placing
  a file at the same relative path as a vanilla asset does **not** replace it.
- Paths in `.sbc` are **relative to the mod root**, falling back to the game's `Content/` if the file is not in
  the mod. A path found in neither shows an error in the F11 debug menu.
- **Models** are referenced from `.sbc` (`<Model>Models\Cubes\Large\antenna.mwm</Model>`). LODs and subparts
  (`subpart_*` empties) are referenced *by the model*: LODs root-relative, subparts relative to the parent model's
  folder ([model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts)). Renaming or moving those files
  breaks them. The game finds a LOD (and a geometry file, below) by cutting the model's absolute path at the
  **first `models`** in it, case-insensitive and anywhere, even inside a folder name, appending the reference,
  and else trying `Content/` (decompiled `MyLODDescriptor.GetModelAbsoluteFilePath`, game build 26815036). So a
  local mod folder whose name contains `models` (`Mods/MyModelsPack/Models/…`) would make its LODs resolve to the
  wrong place; not verified in game.
- **Model textures** are stored as root-relative paths inside the `.mwm`, again mod first, then game. A texture
  found in neither renders black (verified here; the log lines are in [testing.md](testing.md#the-log)).
  `tools/check_mod.py` checks these paths and the LOD and geometry-file references inside each `.mwm`.
- **Other textures** (icons, voxel materials, LCD textures, transparent materials) are referenced from `.sbc`.
- **Sounds** are referenced only by `Audio` definitions; everything else uses the audio definition's subtype.
  Mod sound paths start at the mod root, but game sound paths start in `Content/Audio`, so referencing a vanilla
  sound is awkward: for `.wav`, drop the extension (`<Start>ARC\WEP\ArcWepRifleShotStart3d_01</Start>`); `.xwm`
  files must be copied into the mod.
- Another mod's assets: prefix `..\<workshopId>\` ([mod-structure.md](mod-structure.md#load-order-and-dependencies)).
- All game assets may be used in mods; **DLC assets need the DLC flag** ([publishing.md](publishing.md#dlc-content)).

## Models (`.mwm`)

([wiki: Models](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Models), [ModelXML](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Models/ModelXML))

- An `.mwm` packs a `.fbx` (mesh, UVs, material names, empties/dummies, animation), a `.hkt` (Havok collision) and
  an `.xml` (material → texture links, LODs) into a binary format. It **cannot be turned back into its sources**:
  the collision is compiled Havok data, and bones and animations are not read back. Keep your sources (in the
  copy's `art/`). The mesh, UVs, normals, materials, sections, dummies and LOD references can be read back:
  `tools/mwm_import.py` writes them into a `.blend` ready for `tools/mwm_build.py` (verified here: the industrial
  refinery imported and rebuilt has vanilla's triangles, winding, UVs and normals, apart from the MwmBuilder quirk
  in [model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md#building-one-model)). The Mod SDK's
  `OriginalContent/Models` holds the source `.fbx`/`.hkt`/`.xml` of most vanilla models (checked: 16 967 `.fbx`,
  the industrial refinery's among them).
- Vertex data, as the game reads it (decompiled `MyModelImporter` in `VRage.Render.dll`, `VF_Packer` and
  `PositionPacker` in `VRage.dll`): positions are `HalfVector4` (x, y, z times the fourth value), normals a `Byte4`
  (two 15-bit values for x and y, z from them, its sign in the top bit of the second byte), texture coordinates
  `HalfVector2` with v pointing down (Blender's v is 1 − v). Seen from the front, triangles are wound the other way
  from Blender's faces (verified here by building with `mwm_build.py` and comparing with the vanilla model).
- **Position precision.** `PositionPacker.PackPosition` (`VRage.dll`, the same code in MwmBuilder 0.3.3's copy)
  stores each vertex with w = floor(its largest |coordinate|), clamped to 1…2048, and x/w, y/w, z/w as half floats.
  Half floats step by 2⁻¹⁰ between 1 and 2, so stored positions are up to w·2⁻¹⁰ apart: about 1 mm within 2 m of the
  model's origin, 3 mm at 3–4 m, 6 mm at 6 m (decompiled). Consequences, verified here on a 3×2×3 test block:
  - Two surfaces that face the same way and lie closer than about one and a half steps **flicker** in game
    (z-fighting; seen with a backing plate whose back lay on the plates' backs, and a strip 1 mm proud of a beam
    face, both about 3.5 m from the centre). Faces pressed against a surface facing the other way, or lying on the
    block's outside, are hidden and do not matter.
  - Corners closer than a step can land on one point: MwmBuilder then reports a degenerate triangle
    ([model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md#building-one-model)). Keep vertices about 4 mm
    apart on large blocks (bevels of 2–3 mm in two segments failed, at 3.6 m), and a step apart farther out: on a
    5×3×5 block, parts reach 8–9 m from the centre where the step is 8 mm, and 8 mm bevels, 12 mm grooves and 12 mm
    thick slats collapsed there (verified here with `model_check.py`, which runs MwmBuilder's own test).
    `tools/blender_parts` sizes its bevels, beam grooves and vent slats from where they end up.
  - Texture coordinates are half floats too, so their precision falls the farther they are from zero: a box
    projection in metres from the block's centre gives a 1 cm face 8 m out UVs of about 6 ± 0.008, which round to
    one point (MwmBuilder: "UV is 0-size", [model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md#building-one-model)).
    Moving each part's UVs by whole units towards zero leaves tiling textures as they were and fixes it (verified
    here: the warnings went away).
  - `tools/model_check.py` finds all three in a `.blend` before building.
- `.mwm` files must sit under a folder named `Models` ([mod-structure.md](mod-structure.md)).
- Many vanilla models (5002 of 24162 `.mwm` files, game build 26815036) are split: `<Name>.mwm` holds the
  dummies, sections, LODs and collision, and a `GeometryDataAsset` tag names the file with the mesh,
  `<Name>_LOD0.mwm`, which the game loads in its place (decompiled `MyModel` in `VRage.Game.dll`, `MyMeshData` and
  `MyMwmData` in `VRage.Render11.dll`). MwmBuilder 0.3.3 writes the mesh into the model itself (verified here
  with `tools/mwm_info.py`, which reads both kinds and follows the reference).
- Prefer the game's tiled materials and decals over custom textures: less VRAM, consistent look.
- Model changes to empties/dummies, collisions and animations need a **full game restart** ([testing.md](testing.md)).

### Dummies the game reads

A model's dummies (empties in Blender) give a block its interaction areas, conveyor ports and attachment points.
Names are lower-cased and split on `_` before matching. Sources: decompiled `MyUseObjectsComponent`,
`MyConveyorLine.GetBlockLinePositions`, `MyCharacterDetectorComponent`, `MyHighlightSystem` (`Sandbox.Game.dll`)
and the `[MyUseObject]` classes (`Sandbox.Game.dll`, `SpaceEngineers.Game.dll`), game build 26815036. Verified
here on a cargo-container block: terminal, inventory and conveyor access, full and in-only ports, highlight.

- **Interaction areas**: a dummy `detector_<type>_…` makes an area you aim at and press F. The area is a unit cube
  (−0.5…0.5) transformed by the dummy's matrix, so the empty's **scale is the box size in metres** (a Blender cube
  empty at display size 0.5 draws exactly that box); rotation is kept. `<type>` is the second part of the name:
  `terminal`, `conveyor` and `inventory` (both open the inventory), `textpanel`, `panel` (button panel), `door`,
  `advanceddoor`, `cockpit`, `cryopod`, `block` (medical room), `wardrobe`, `ladder`, `maintenance`, `store`,
  `contract`, `ATM`, `jukebox…`, `vendingMachine…`, among others; which ones work on which block class is not
  verified beyond terminal, conveyor and inventory on a cargo container.
- **Highlight**: a custom property `highlight` on an area dummy lists, separated by `;`, the model **sections**
  outlined when aiming at it (otherwise the box itself is outlined); `highlighttype` = `edge` gives an edge
  highlight. A section is a mesh named `<x>_section…`; MwmBuilder only makes sections under certain conditions
  ([model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts)).
- **Conveyor ports**: every dummy `detector_conveyor…` (`detector_conveyor_1`, `detector_conveyorline_1`, …) is a
  port, on blocks that have conveyor endpoints (cargo containers, production blocks, …). The dummy's **position**
  picks the port: the block cell it lies in (clamped into the block) and the face in the dominant direction from
  that cell's centre, so put it at the face centre. A third part `small` makes it a small-conveyor port; `in` or
  `out` (third or fourth part) lets items pass only into or out of the block. `detector_conveyor_…` is also an
  inventory access area; `detector_conveyorline_…` is a port only (its use-object type `conveyorline` does not
  exist).
- Other names the game looks for (`subpart_`, `detector_upgrade`, `detector_shiptool`, `thruster_flame`,
  `muzzle_…`, `camera`, `light_`, …): SEUT's dummy presets (its asset pack's `Config/dummies.cfg`) list them
  with short descriptions; subparts are in [model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts).

## Textures

([wiki: Assets](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Assets#Creating_Textures),
[Materials](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Materials))

Model materials use up to four textures, named by suffix:

| Suffix | Channels | Format |
|---|---|---|
| `_cm` ColorMetal | RGB colour, A metalness | `BC7_UNORM_SRGB` |
| `_ng` NormalGloss | RGB normal map, A gloss (inverse roughness) | `BC7_UNORM` |
| `_add` Extensions | R ambient occlusion (white = none), G emissive, B unused, A paintability | `BC7_UNORM_SRGB` |
| `_alphamask` | grey > 50 % visible, else invisible (no translucency) | `BC4_UNORM` |

- Model textures: power-of-two sizes (4 to 8192, width and height independent), mipmaps recommended.
- Voxel textures: exactly 2048×2048, all mipmaps, `_cm`/`_add` `BC7_UNORM_SRGB`, `_ng` `BC7_UNORM`, or they render pink.
  Max 128 visible voxel materials in total; vanilla uses about half.
- BC7 is not readable by many programs, Blender included. SEUT converts game textures for Blender.
- Conversion tool: the game's `texconv.exe`. Commands per texture type are on the
  [Materials](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Materials) page, e.g. `_cm`:
  `texconv <in> -ft DDS -f BC7_UNORM_SRGB -sepalpha -sRGB -y -o <outdir>`. On Linux it runs under Wine
  ([model-pipeline/textures-audio.md](model-pipeline/textures-audio.md)).
- Icons and LCD textures may be `.dds` or `.png`. A texture changed while the game runs can be reloaded from the
  F11 debug menu (Reload Textures) without reloading the world.
- **Block icons** in vanilla are 128×128 `BC7_UNORM_SRGB` with all 8 mips (380 of 400 sampled; the rest DXT5),
  transparent background, the block seen from its front-left and about 20° above, with mild perspective, framed so
  it spans 96 px with a 16 px margin, paint shown as a light grey (verified here by reading the files, and by
  matching renders: `tools/mwm_build.py --icon` reproduces the large cargo container's and the interior pillar's
  icon framing to the pixel).

## Sounds

([wiki: Assets](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Assets#Creating_Sounds))

- Standard format: **44,100 Hz, 16-bit, mono**. Sounds played in 3D space (blocks, sound block, jukebox) **must be
  mono**; 2D/HUD sounds may be stereo.
- `.wav` or `.xwm`. `.xwm` is compressed but can carry dead space at the end, so loops use `.wav`.
- Convert `.wav` ↔ `.xwm` only with the game's own `xWMAEncode.exe`; copies from other games cause problems.
  It runs under Wine on Linux, and its output plays in game ([model-pipeline/textures-audio.md](model-pipeline/textures-audio.md)).
- Every sound needs an `Audio` definition ([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Reference/SBC/Audio_Definition));
  start from `templates/sbc/Audio.sbc`.
- A name that references a sound (a block's sound element, a Sound Block entry) is looked up as the exact
  Audio subtype first, then as `Arc<name>` and `Real<name>`; vanilla's `Arc…`/`Real…` pairs are how arcade and
  realistic sound modes get different versions. If none exists, the log says `Could not find any sound for '<name>'`
  (decompiled `Sandbox.Game.Entities.MySoundPair.Init`).
- **The Sound Block's list comes from `SoundCategory` definitions, not from the Audio `<Category>` element.**
  It lists every sound of every public `SoundCategory` (vanilla: `Content/Data/SoundCategories.sbc`); `Id` is the
  name above, `SoundName` a localization key, shown as literal text when no such key exists (decompiled
  `MySoundBlock.FillListContent` and `MySoundCategoryDefinition.Init`). A mod adds its own category with a new
  SubtypeId; start from `templates/sbc/SoundCategories.sbc`. Verified here: an Audio definition with `<Category>Sb`
  alone did not appear; added to a mod category, it appeared under its `SoundName` and played.
- On Linux, `.wav` can be prepared natively (e.g. `ffmpeg -i in.flac -ac 1 -ar 44100 -sample_fmt s16 out.wav`);
  this needs no game tool.
