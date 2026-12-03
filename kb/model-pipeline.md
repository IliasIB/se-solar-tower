# Model pipeline: Blender to `.mwm`

The standard way to make a model is Blender with the **SEUT** add-on
([wiki: SEUT](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities)), which drives the
Windows tools that build `.mwm` files. **None of that pipeline is supported on Linux.** This page has the supported
(Windows) route and an experimental Wine route. On this machine `texconv`, `xWMAEncode` and MwmBuilder run under Wine;
the SEUT pipeline itself and Havok collision have not been tried, and no Wine-built model has been loaded in game.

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

## Route B: Wine on Linux (experimental, not verified)

Untested ideas, in order of increasing effort. Record what works in this file and move it out of "not verified".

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
- MwmBuilder 0.3.3 **runs on Wine Mono and writes meshes with materials** (verified here with a one-material
  cube; see [MwmBuilder without SEUT](#mwmbuilder-without-seut)). `winetricks dotnet48` is not needed for it.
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
- MwmBuilder's `/x:` materials library for vanilla materials is the Mod SDK's
  `OriginalContent/Materials` folder (`Materials.xml` and the per-category files); a model's XML names a vanilla
  material with `<MaterialRef Name="…"/>` (SEUT source: `export/seut_export_utils.py`, `export_xml`).
- No `binfmt_misc` handler for Wine is registered by default on Fedora (`/proc/sys/fs/binfmt_misc/` held only
  `register` and `status`, checked 2026-12-03). Registering one needs root.

## MwmBuilder without SEUT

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
- **Collision**: no Havok step was run, so the `.mwm` has no collision shape. SEUT makes the `.hkt` in three steps
  (SEUT source: `export/seut_ot_export.py`, `export/havok/seut_havok_hkt.py`): export the collision collection
  (at most 10 objects, each a Blender rigid body, no unapplied modifiers, no `COMPOUND` shape) with SEUT's custom
  FBX exporter, which writes the rigid-body shape into the FBX, as `<name>.hkt.fbx`; run
  `FBXImporter.exe <name>.hkt.fbx <name>.hkt` (shipped in SEUT's `tools/` folder); then
  `hctStandAloneFilterManager.exe -t -s <options>.hko -p <name>.hkt <name>.hkt` with SEUT's `default.hko` filter
  set, accepting exit codes 0 and 1. The SEUT wiki links Havok Content Tools 2013 (x64) only as a Google Drive file,
  not a vendor download ([wiki: SEUT, Downloads](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities)).
  Under Wine, `FBXImporter.exe` runs in the framework's prefix with no extra runtime and writes the intermediate
  `.hkt` (verified here on the stock-exported cube; it reports Havok build 2013.1.0-r1 and prints harmless
  `MESA-EGL` and `Flushing denormals` warnings). Give it Wine `Z:\…` paths; the output lands in the output path's
  folder. Whether that `.hkt` holds a collision shape without SEUT's exporter, and the filter-manager step, are not
  verified.

## Textures and audio without SEUT

Both single-file tools run under Wine 11.22 in a fresh prefix, no extra runtimes needed (verified here: a 256×256
RGBA PNG became a DDS with DXGI format 99 = `BC7_UNORM_SRGB` and 9 mips; a 1 s 16-bit mono WAV became a
`RIFF`/`XWMA` file with format tag `0x161`). Each call takes about 5 s, mostly Wine start-up. Whether the game
loads these outputs is not verified.

```sh
export WINEPREFIX=~/.local/share/se-modding/wine WINEDEBUG=-all
T="$(python3 tools/se_paths.py --get game_tools)"
wine "$T/TexturePacking/Tools/texconv.exe" -nogpu -ft DDS -f BC7_UNORM_SRGB -sepalpha -sRGB -y -o out in_cm.png
wine "$T/xWMAEncode.exe" in.wav out/in.xwm
```

texconv prints `WARNING: using BC6H / BC7 CPU codec` with `-nogpu`; that is expected.

Native Linux alternatives, also not verified for SE: AMD Compressonator's CLI (BC7 encoding) for textures, and
plain `.wav` (no conversion needed) for sounds ([assets.md](assets.md#sounds)).

## Checking a model in game

From the [Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block):
place it in creative (textures, colour, skins), check mountpoints and mirroring on a mirrored grid, grind it in
survival to see each build stage, test collisions, and change *Model Quality* in graphics settings to see LODs
(Medium never shows LOD0 and halves LOD distances; Low quarters them). Model changes need a full game restart.
