# Model pipeline: Blender to `.mwm`

The standard way to make a model is Blender with the **SEUT** add-on
([wiki: SEUT](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities)), which drives the
Windows tools that build `.mwm` files. **None of that pipeline is supported on Linux.** This page has the supported
(Windows) route and an experimental Wine route. On this machine `texconv`, `xWMAEncode`, MwmBuilder and the Havok collision
tools run under Wine, and a block whose model, collision and icon were built that way loads and works in game
(verified here, game version 01_211_019), as do LODs, build stages and subparts. SEUT itself has not been tried.

## Why Linux is a problem

SEUT shells out to Windows executables: `FBXImporter.exe` (custom, shipped with SEUT's assets),
`MwmBuilder.exe`, Havok's `hctStandAloneFilterManager.exe`, `texconv.exe` and `FBX2glTF-windows-x64.exe` (SEUT source:
`export/seut_export_utils.py`, `materials/seut_ot_texture_conversion.py`, `importing/seut_ot_import.py`). Its author
closed the Linux request as *wontfix*: "SEUT relies on external EXE files that are not compatible with linux, such
as Mwmbuilder, texconv, havok and a custom fbximporter. All of these are essential to export assets."
([issue #385](https://github.com/enenra/space-engineers-utilities/issues/385)).

## Route A: Windows (supported)

From the [SEUT Installation Guide](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Tools/SEUT/Installation_Guide):

1. Install Blender (SEUT 1.2.1 targets Blender 4.5; 1.2.2-alpha targets 5.1+), the SEUT zip, **Havok Content
   Tools 2013 (x64)**, **.NET Framework 3.5 SP1**, **VC++ 2012 redistributable (x86)**, and the **Space Engineers
   Mod SDK** from Steam → Library → Tools. Download links are on the SEUT wiki page.
2. In Blender: Preferences → Add-ons → Install the zip. In SEUT's preferences set *Game Directory*, an *Asset
   Directory* (≥ 15 GB free, outside the game and SDK folders), run *Update Textures from Game Files* (30+ min),
   *Download & Install* Assets and MWMBuilder, and point *Havok File Manager* at `hctStandAloneFilterManager.exe`.
3. In the 3D viewport, N → SEUT tab → *Initialize SEUT Scene*. Set the SubtypeId (it names the `.mwm`) and the mod
   folder.
4. Export writes `.mwm` files under the mod's `Models/` and a starter `Data/CubeBlocks/<SubtypeId>.sbc`.

To use this with the framework: set SEUT's mod folder to the project's `Content/` folder, or copy the exported
`Models/`, `Textures/` and `.sbc` into it. Keep the `.blend` in `art/`. Then finish the definition from vanilla
([procedures.md](procedures.md#add-a-block-with-a-custom-model)).

## Route B: Wine on Linux (experimental)

`tools/mwm_build.py` runs the four steps below on a `.blend`
([procedures.md](procedures.md#build-a-model-on-linux)).

Ways to run the Windows tools, in order of increasing effort. What has been tried is in the sections below
([MwmBuilder without SEUT](#mwmbuilder-without-seut), [Collision under Wine](#collision-under-wine)); SEUT itself
has not.

1. **Blender native + SEUT + Wine via binfmt.** SEUT runs its tools with `subprocess(..., shell=True)` on a path
   ending in `.exe`. If the system has Wine registered with `binfmt_misc` (check
   `ls /proc/sys/fs/binfmt_misc/ | grep -i wine`), Linux can execute `.exe` files directly through Wine. SEUT
   also builds Windows-style paths and calls `explorer`, so expect breakage. Unknown whether Havok's filter manager
   or FBXImporter work under Wine.
2. **Run Windows Blender + SEUT entirely inside a Wine prefix.** Plausible but heavy; GPU/OpenGL under Wine is a
   risk.
3. **A Windows VM** (e.g. GNOME Boxes or virt-manager) or another Windows PC is the reliable fallback: run Route A
   there and hand the exported files to the Linux repo (shared folder or git).

Practical notes for any Wine attempt:

- Use a dedicated prefix, not `~/.wine` and not the game's Proton prefix:
  `export WINEPREFIX=~/.local/share/se-modding/wine`. Wine creates the prefix folder but not its parent: run
  `mkdir -p ~/.local/share/se-modding` first, or Wine stops with `chdir to … : No such file or directory`
  (verified here, Wine 11.22 staging).
- Initialise it once with Mono/Gecko prompts suppressed: `WINEDLLOVERRIDES="mscoree,mshtml=" wineboot -i`
  (verified here; it prints harmless `MESA-EGL` warnings). `WINEDEBUG=-all` silences Wine's own debug output.
- .NET Framework programs need a .NET runtime in the prefix. MwmBuilder targets .NET Framework 4.6.1 (read from
  its `.exe`); SEIconStudio is .NET too. The cheap option is Wine Mono: Wine 11.22 expects
  `wine-mono-11.3.0-x86.msi` (the version string is in `appwiz.cpl`), from
  `https://dl.winehq.org/wine/wine-mono/11.3.0/`, installed with `wine msiexec /i wine-mono-11.3.0-x86.msi /qn`
  (verified here; it lands in `drive_c/windows/mono/`). The heavy option is `winetricks dotnet48`.
- MwmBuilder 0.3.3 **runs on Wine Mono and writes meshes with materials and collision** (verified here with a
  one-material cube; see [MwmBuilder without SEUT](#mwmbuilder-without-seut)). `winetricks dotnet48` is not needed.
- SEUT downloads MwmBuilder from the `cstahlhut/MWMBuilder` GitHub releases (SEUT source:
  `utils/seut_repositories.py`); the repo redirects to `stolliemods/MWMBuilder`, latest release `v0.3.3`
  (`StollieMWMBuilder_0.3.3.zip`, checked 2026-12-03). It calls it as
  `MwmBuilder.exe /f /s:<dir> /m:<SubtypeId>*.fbx /o:<out> /x:<materials>` (SEUT source:
  `export/seut_mwmbuilder.py`). The zip ships AssimpNet with native `runtimes/` for win, linux and osx.
- Route B1 needs Blender's `subprocess` to reach host Wine. A **flatpak Blender cannot**: the flatpak sandbox has
  no `wine` and no `binfmt_misc` passthrough. Use Blender from the distribution (Fedora: `sudo dnf install
  blender`) or the blender.org tarball for this route.
  Headless export from a flatpak Blender does work:
  `flatpak run --filesystem=<dir> org.blender.Blender -b --factory-startup --python <dir>/script.py -- <args>`.
  The flatpak has a private `/tmp` and its own working folder, so give absolute paths and share the folder with
  `--filesystem` (verified here, Blender 5.2: the stock `bpy.ops.export_scene.fbx` wrote a binary FBX).
  With a native Blender it is simply `blender -b --factory-startup --python script.py -- <args>` (verified here,
  Fedora's Blender 5.2.4). That build logs an OpenColorIO error at start-up (its `config.ocio` is version 2.5,
  the system OpenColorIO library 2.4.2); FBX export is unaffected, colour management in renders not checked.
- MwmBuilder's `/x:` materials library for vanilla materials is the Mod SDK's
  `OriginalContent/Materials` folder (`Materials.xml` and the per-category files); a model's XML names a vanilla
  material with `<MaterialRef Name="…"/>` (SEUT source: `export/seut_export_utils.py`, `export_xml`).
- No `binfmt_misc` handler for Wine is registered by default on Fedora (`/proc/sys/fs/binfmt_misc/` held only
  `register` and `status`, checked 2026-12-03). Registering one needs root.

## MwmBuilder without SEUT

**Result**: a 2.5 m cube built this way (stock Blender FBX with an image node, `MaterialRef` to
`PaintedMetal_Darker`, `.hkt` from [Collision under Wine](#collision-under-wine)) loads in game as a large-grid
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
  the block was not paintable, as the alpha's meaning in [assets.md](assets.md#textures) says.
- **Collision** goes in as `<Name>.hkt` next to `<Name>.fbx`: MwmBuilder embeds it if it exists
  (decompiled `ProgramContext.ReadExternalFile`; verified here: the 8.7 kB `.hkt` appeared byte for byte in the
  `.mwm`). Without it the model has no collision shape. See [Collision under Wine](#collision-under-wine).

## Collision under Wine

SEUT makes the `.hkt` in three steps (SEUT source: `export/seut_ot_export.py`, `export/havok/seut_havok_hkt.py`).
All three run under Wine without SEUT (verified here: Wine 11.22, Havok Content Tools 2013.1, a 2.5 m box):

1. **Collision FBX** `<Name>.hkt.fbx`: the collision objects (at most 10, no unapplied modifiers, no `COMPOUND`
   shape). SEUT's custom FBX exporter writes six properties on each Blender rigid body: `hkTypeRigidBody` =
   `hkRigidBody`, `mass`, `friction`, `restitution`, `hkTypeShape` = `hkShape`, `shapeType` (`Box`, `Sphere`,
   `Cylinder`, `Capsule`, `Hull`, `Mesh`), and `extraRadius` when the collision margin is on
   (`export/seut_custom_fbx_exporter.py`). **Blender's stock exporter does the same** when the object has these as
   custom properties and `use_custom_props=True` is passed. Without them the filter reports
   `No rigid bodies created`; with them, `Created 1 rigid bodies`. Without `extraRadius` it warns that the
   calculated extra radius is 0.
   **Transforms**: the game keeps only the *shapes* of a `.hkt` and drops each rigid body's transform:
   `MyModel` loads it with `HkShapeLoader.LoadShapesListFromBuffer` into a `List<HkShape>` (decompiled
   `VRage.Game.dll`). So a collision object's position and rotation must end up inside its shape. SEUT exports
   the collision FBX with `bake_space_transform=True` and the visual FBX without
   (`export/seut_export_utils.py`, `export_to_fbxfile`). With Blender's stock exporter (5.2) that alone breaks
   anything off-centre: it bakes only the axis swap into the vertices and keeps the object's offset in the
   node transform, which the game ignores. Two off-centre boxes then show up crossed at the block centre
   (verified here in game with F11 physics primitives, and in the `.hkt` written as XML by setting
   `xmlFormat` to `true` in the `.hko`). Baking each collision object's world transform into its mesh and
   leaving the object at the origin fixes it: the filter wraps each offset box in an `hkpConvexTranslateShape`
   or `hkpConvexTransformShape` in SE axes (verified here: in the XML `.hkt`, and in game on an off-centre
   L-shape with F11 physics primitives and by walking on it; `tools/mwm_build.py` does this). Baking world
   transforms also covers rotated and parented collision objects: a rotated Box collider stays an oriented box
   (an `hkpBoxShape` with the true half-extents in an `hkpConvexTransformShape` carrying the rotation), not an
   axis-aligned box around it (verified here: a box turned 45° about up, a box tilted 30° parented to a turned
   convex hull with unapplied scale; right in the XML `.hkt` and in game with F11 physics primitives).
   FBXImporter's raw output is already an XML tagfile.
2. **FBXImporter**: `FBXImporter.exe <Name>.hkt.fbx <Name>.hkt`, shipped in SEUT's `tools/` folder (in its git
   repository). It needs no extra runtime, has Havok 2013.1 built in, and prints harmless `MESA-EGL` and
   `Flushing denormals` warnings. The output lands in the output path's folder.
3. **Filter manager**: `hctStandAloneFilterManager.exe -t -s <options>.hko -p <Name>.hkt <Name>.hkt` with SEUT's
   `export/havok/default.hko` (rigid bodies, prune types, write tagfile). SEUT accepts exit codes 0 and 1.

Installing Havok Content Tools 2013 (x64) in the framework's prefix: the SEUT wiki links it, and the VC++ 2012
x86 redistributable, only as Google Drive files, not vendor downloads
([wiki: SEUT, Downloads](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities)). The Havok
file is an NSIS installer: `wine HavokContentTools_2013-1-0_20130717_64Bit_PcXs.exe /S` installs to
`C:\Program Files\Havok\HavokContentTools\` (verified here). Even with `/S` it shows two popups; dismiss both:
a warning that no Maya module file could be created (the Maya plugin, not used) and a DirectX error from the
bundled `dxwebsetup.exe` (the web installer fails under Wine; the filter manager runs without it). VC++ 2012 was
installed first (`vcredist_x86.exe /install /quiet /norestart`); whether Havok needs it is not verified.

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
  empty and faced the way it did in Blender (verified here).
- MwmBuilder output is not byte-for-byte reproducible: two builds of the same input differ in 16 bytes
  (verified here), so compare `.mwm` files by content, not by hash.

## Textures and audio without SEUT

Both single-file tools run under Wine 11.22 in a fresh prefix, no extra runtimes needed (verified here: a 256×256
RGBA PNG became a DDS with DXGI format 99 = `BC7_UNORM_SRGB` and 9 mips; a 1 s 16-bit mono WAV became a
`RIFF`/`XWMA` file with format tag `0x161`). Each call takes about 5 s, mostly Wine start-up. A BC7 block icon
made this way shows in the G menu, and a 3 s 44.1 kHz mono tone encoded this way (48 kbit/s, xWMAEncode's
default) plays cleanly from a Sound Block as a `D3` sound (both verified here).

```sh
export WINEPREFIX=~/.local/share/se-modding/wine WINEDEBUG=-all
T="$(python3 tools/se_paths.py --get game_tools)"
wine "$T/TexturePacking/Tools/texconv.exe" -nogpu -ft DDS -f BC7_UNORM_SRGB -sepalpha -sRGB -y -o out in_cm.png
wine "$T/xWMAEncode.exe" in.wav out/in.xwm
```

texconv prints `WARNING: using BC6H / BC7 CPU codec` with `-nogpu`; that is expected. It names the output
`<input>.DDS` with an **upper-case extension** (verified here); add `-l` to get lower-case file names, matching the
`.dds` the definitions use.

Native Linux alternatives, also not verified for SE: AMD Compressonator's CLI (BC7 encoding) for textures, and
plain `.wav` (no conversion needed) for sounds ([assets.md](assets.md#sounds)).

## Checking a model in game

From the [Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block):
place it in creative (textures, colour, skins), check mountpoints and mirroring on a mirrored grid, grind it in
survival to see each build stage, test collisions, and change *Model Quality* in graphics settings to see LODs
(Medium never shows LOD0 and halves LOD distances; Low quarters them). Model changes need a full game restart.
