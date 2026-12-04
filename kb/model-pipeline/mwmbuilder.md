# MwmBuilder without SEUT

How MwmBuilder turns a Blender FBX into a `.mwm`, without SEUT: inputs, materials, LODs, build stages, dummies
and sections. Collision has [its own page](collision.md).

## Building one model

**Result**: a 2.5 m cube built this way (stock Blender FBX with an image node, `MaterialRef` to
`PaintedMetal_Darker`, `.hkt` from [Collision under Wine](collision.md)) loads in game as a large-grid
block: right size, painted-metal material, collision box works (verified here, game version 01_211_019, local mod
with a `CubeBlock` based on vanilla `LargeInteriorPillar`; no errors in either log).

Calling MwmBuilder by hand on a Blender FBX is the smallest test of the model step. All verified here (MwmBuilder
0.3.3, Wine 11.22, Wine Mono 11.3.0, Blender 5.2 stock FBX exporter), except where marked:

- **Input**: `<Name>.fbx` plus `<Name>.xml` next to it. The XML is a `<Model Name="…">` with `Parameter`s
  (`RescaleFactor` 1.0, `Centered` false, `RescaleToLengthInMeters` false) and one `<MaterialRef Name="…"/>` or
  inline `<Material>` per material (SEUT source: `export_xml`). MwmBuilder reads it: an unknown `MaterialRef` logs
  `Referenced material: … was not found in material libraries`, and an inline copy of a vanilla material logs
  `… is already defined in the processor`.
- **Paths**: the source path must contain a `Models\` folder, or the build fails with
  `Couldn't find 'models\' in path provided` (SEUT exports into the mod's `Models/`). The `/o:` folder must exist
  (`Cannot find output path`). The `.mwm` is written **next to the source FBX**, not into `/o:`. Give paths as
  Wine `Z:\…` paths.
- **Scale**: Blender's stock exporter with `global_scale=0.01` and `apply_scale_options='FBX_SCALE_NONE'` gives a
  true-size model (a 2.5 m cube had a ±1.25 bounding box); SEUT's `0.1` gives 10× too big with the stock exporter.
  SEUT's axis settings are `axis_forward='Z'`, `axis_up='Y'` (SEUT source: `export_to_fbxfile`).
- **Materials need a diffuse texture in the FBX.** MwmBuilder attaches a material to a mesh part only if the FBX
  material has a diffuse texture; otherwise it skips the material silently and the part has none (decompiled
  MwmBuilder 0.3.3: `MyMeshPartSolver.SetMaterial` and `MyModelProcessor.ConvertMaterial` return early when
  `GetMaterialTextureCount(TextureType.Diffuse) == 0`). In Blender that means an Image Texture node linked to the
  Base Color input; the image file need not exist, the textures come from the material library (SEUT's materials
  have such a node). Verified here: without the node the part's material flag was `0`; with it, `1`, followed by
  `PaintedMetal_Darker` and its `ColorMetalTexture` etc. from the Mod SDK library.
- **Material hash**: each mesh part in a `.mwm` starts with a hash of the material name, its indices, then a byte
  that is `1` when a material description follows (name, textures, technique). Vanilla files carry the 32-bit .NET
  Framework `string.GetHashCode()` (`PaintedMetal_Darker` → `0xa402dcd2`); under Wine Mono the hash differs
  (`0xdccc3c78`). The game ignores it: `m_MaterialHash` is read in `MyMeshPartInfo.Import` (`VRage.Render.dll`)
  and used nowhere else in `Bin64` (verified here by decompiling and by `grep -la m_MaterialHash Bin64/*`;
  game build 26815036).
- **Custom materials** go in the XML as an inline `<Material Name="…">` with `<Parameter>`s: `Technique` (MESH,
  ALPHA_MASKED, GLASS, …, the values the Mod SDK's material files use) and `ColorMetalTexture`,
  `NormalGlossTexture`, `AddMapsTexture`, `AlphamaskTexture` as root-relative `Textures\…\x_cm.dds` paths (SEUT
  source: `create_mat_entry`). MwmBuilder stores every parameter whose name contains `Texture` as written and does
  not check that the file exists (decompiled `MyModelProcessor`). Verified here in game: a material with `_cm`,
  `_ng`, `_add` images converted by texconv under Wine (BC7, full mips) showed its texture; with `_add` alpha 0
  the block was not paintable, as the alpha's meaning in [assets.md](../assets.md#textures) says.
- **Normals** come from the FBX: MwmBuilder imports it with Assimp (`CalculateTangentSpace`,
  `JoinIdenticalVertices`, `Triangulate`, `GenerateSmoothNormals`, `SplitLargeMeshes`, `LimitBoneWeights`,
  `SortByPrimitiveType`, `FindInvalidData`, `GenerateUVCoords`, `FlipWindingOrder`; decompiled
  `MyModelBuilder`). Sometimes it writes a mesh part's normals **reversed** although the FBX has them right:
  seen here on the industrial refinery's `Chrome` part, rebuilt from a `.blend` with the vanilla normals as custom
  normals. Every normal of that part came out reversed, also alone and under another material name; the same
  geometry without custom normals, every other part of the model, and a plain Blender cube with `Chrome` came out
  right (verified here by reading the FBX and the `.mwm` back). The cause is not known. `tools/mwm_build.py` warns
  when a part's normals mostly face away from their triangles. In game the user saw nothing wrong with that block
  (lighting of the part not looked at separately; not verified).
- **Every mesh needs a UV map.** A mesh made with `bmesh` or from raw vertices has none; MwmBuilder then logs
  `ERROR` from `MyModelBuilder.LogUVError` and writes no `.mwm` (verified here). Blender's primitives come with UVs;
  for generated meshes a box projection is enough for tiling vanilla materials (verified here in game: the
  heliostat of the Quasar Solar Towers mod, 1 UV unit per 1.25 m, looked right to the user).
- **Warnings worth fixing.** MwmBuilder prints each warning's text on the line after `WARNING:`
  (`tools/mwm_build.py` shows it, counted). Two seen here on generated meshes:
  - `Mesh has UV with 3 identical vectors in a row, this likely means you have a face with an UV is 0-size which
    will cause SE to make the entire model shaderless` (MwmBuilder's own text; the shaderless effect is its claim,
    not tested here). Causes here: the side faces of a box mapped from only two of its axes, non-flat polygons
    where bevels meet, mapped by their average normal, and small faces far from the centre whose UVs are large
    numbers (they are stored as half floats, [assets.md](../assets.md#models-mwm)). Triangulate, map each triangle
    from the plane it faces most, and keep UVs near zero.
  - `Model contains degenerated triangle (indices …)`: two corners of a triangle within 0.01 mm of each other
    *after* packing the positions (`ReportDegeneratedTriangles` with `MyUtils.IsWrongTriangle`, decompiled
    MwmBuilder 0.3.3). Packing rounds to steps of up to a few millimetres away from the origin
    ([assets.md](../assets.md#models-mwm)), so small bevels far out collapse while Blender sees nothing wrong. Causes
    here: bevels that met on thin plates, and 2–3 mm bevel segments 3.6 m from the centre. `tools/model_check.py`
    applies the same test.
- **Collision** goes in as `<Name>.hkt` next to `<Name>.fbx`: MwmBuilder embeds it if it exists
  (decompiled `ProgramContext.ReadExternalFile`; verified here: the 8.7 kB `.hkt` appeared byte for byte in the
  `.mwm`). Without it the model has no collision shape. See [Collision under Wine](collision.md).


## LODs, build stages and subparts

How MwmBuilder 0.3.3 and the game handle the extra models of a block. Decompiled MwmBuilder (`MyModelBuilder.Build`,
`MyModelProcessor.CalculateMetadata`, `ProgramContext.ProcessFile`) and game (`VRage.Game.dll`:
`MyEntitySubpart.GetSubpartFromDummy`, `MyEntity` model init), game build 26815036. `tools/mwm_build.py` builds all
of them from one `.blend`; a block with a LOD, three build stages (one with its own LOD) and a subpart built that
way works in game (verified here: stages while welding in survival, LOD switch beyond its distance, subpart
in place and facing the right way, no errors in the log).

- **One XML per FBX.** MwmBuilder builds every FBX matching `/m:` as its own `.mwm` and reads `<Name>.xml` and
  `<Name>.hkt` next to each one. SEUT runs it once with `/m:<SubtypeId>*.fbx` over all of them.
- **LODs** are found by file name: for `<Name>.fbx` it looks for `<Name>_LOD1.fbx`, `<Name>_LOD2.fbx`, … in the
  same folder and stops at the first missing one. The n-th `<LOD Distance="…">` of `<Name>.xml` gives LOD n its
  distance; the reference stored in the `.mwm` is built from the source folder's path from its last `models\` on
  plus `<Name>_LOD<n>` (e.g. `Models\Cubes\Large\X_LOD1`), whatever the XML's `<Model>` says (a different one only
  logs `name differs`). So the source folder must mirror the mod's `Models/` path, or the game looks in the wrong
  place. The Mod SDK's model XMLs show the same form (`OriginalContent/Models/Components/PowerCellComponent.xml`).
  A build stage has its own LODs the same way (`X_BS1_LOD1`).
- **Build stages** are ordinary separate models (SEUT names them `<SubtypeId>_BS<n>`), listed in the block's
  `<BuildProgressModels>` with a `BuildPercentUpperBound` each; vanilla uses even steps ending at `1.00`. SEUT gives
  a build stage without collision of its own a copy of the main model's `.hkt` (`export/seut_ot_export.py`,
  `export_mwm`).
- **Dummies**: every FBX node that has metadata (custom properties) and no mesh becomes a dummy, with its transform
  combined through its parents, and its properties as custom data; `dummy_` is removed anywhere in the name;
  duplicate names are an error. Via `mwm_build.py`: 1 Blender unit = 1 m; Blender −Y/+Y/+X/+Z → the block's
  Front/Back/Left/Up (verified here by reading the `.mwm` back).
  Blender's stock exporter with `use_custom_props=True` and empties in `object_types` writes an empty's custom
  properties so that they arrive (verified here: name and `file` value inside the `.mwm`).
- **Subparts**: the game turns each dummy whose name contains `subpart_` and that has a `file` property into a
  subpart, on any entity. The subpart's name is the rest after `subpart_`; its model is
  `<folder of the parent model>\<file>.mwm`, so `file` is the model name without extension, relative to the parent
  model's folder. Its starting transform is the dummy's, normalised (scale dropped).
- **Sections**: MwmBuilder makes a section of each node named `<x>_section…` (regex
  `^(?<prefix>.+)_section_?(?<suffix>.*)$`), but only among the children of the FBX's **first top-level node**
  (`GenerateMeshSections`): parent everything to one root object, as SEUT expects (warnings W005–W007). Verified
  here: a top-level `Screen_section` gave no section; parented to the root mesh, its `highlight` works in game.
- **Subpart axes**: SEUT exports a subpart model with `axis_forward='-Z'` instead of `'Z'`, the parent with `'Z'`
  (`export_to_fbxfile`). With the stock exporter that gives the right result: an asymmetric subpart sat at its
  empty and faced the way it did in Blender (verified here). What scripts see: the subpart model's contents sit
  rotated 180° about Up in the subpart's own frame (Blender front = the subpart's local Backward, +Z), and the
  parent's `subpart_` dummy matrix holds the opposite 180° turn (X and Z negated, read back with `mwm_info.py
  --matrix`), so the two cancel. A `subpart_` dummy inside a subpart model has no turn. Verified here in game with
  nested subparts built by `mwm_build.py`: dropping the dummy's turn put the mesh backwards. A script that rotates
  subparts must keep the start matrices ([mod-scripting.md](../mod-scripting.md#recipes)).
- **A `subpart_` dummy below the origin came out with its height negated** once: an empty at Blender z −0.77 read
  back at +0.77 with `mwm_info.py`, in two different block models, while a small test file with an empty at z −1
  came out right. Cause not known (not verified). Putting the subpart dummies at the origin (on the turning axes)
  and moving the subpart's mesh inside its own model avoids the question; built that way, the subparts sat right in
  game (verified here).
- **A block whose main model does not fill its cells** (e.g. most of its volume is a subpart): `mwm_build.py`
  takes `<Size>` from the main model's bounding box, so it gets the size wrong and refuses the mountpoint planes.
  Leave the `MountPoints` collection out and write `<Size>` and `<MountPoints>` in the definition by hand (verified
  here).
- MwmBuilder output is not byte-for-byte reproducible: two builds of the same input differ in 16 bytes
  (verified here), so compare `.mwm` files by content, not by hash.
