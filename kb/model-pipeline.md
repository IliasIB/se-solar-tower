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

Ways to run the Windows tools, in order of increasing effort. What has been tried is in
[MwmBuilder without SEUT](model-pipeline/mwmbuilder.md) and [Collision under Wine](model-pipeline/collision.md);
SEUT itself has not.

1. **Blender native + SEUT + Wine via binfmt.** SEUT runs its tools with `subprocess(..., shell=True)` on a path
   ending in `.exe`. If the system has Wine registered with `binfmt_misc` (check
   `ls /proc/sys/fs/binfmt_misc/ | grep -i wine`), Linux can execute `.exe` files directly through Wine. SEUT
   also builds Windows-style paths and calls `explorer`, so expect breakage. Unknown whether Havok's filter manager
   or FBXImporter work under Wine.
2. **Run Windows Blender + SEUT entirely inside a Wine prefix.** Plausible but heavy; GPU/OpenGL under Wine is a
   risk.
3. **A Windows VM** (e.g. GNOME Boxes or virt-manager) or another Windows PC is the reliable fallback: run Route A
   there and hand the exported files to the Linux repo (shared folder or git).

## Pages

| Question | File |
|---|---|
| Wine prefix, Wine Mono, Blender (native or flatpak), Havok install | [model-pipeline/wine.md](model-pipeline/wine.md) |
| MwmBuilder by hand: inputs, paths, scale, materials, LODs, build stages, dummies, subparts, sections | [model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md) |
| Collision `.hkt`: collision FBX, FBXImporter, Havok filter manager, transforms | [model-pipeline/collision.md](model-pipeline/collision.md) |
| Textures (`texconv`) and sounds (`xWMAEncode`) under Wine | [model-pipeline/textures-audio.md](model-pipeline/textures-audio.md) |

## Checking a model in game

From the [Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block):
place it in creative (textures, colour, skins), check mountpoints and mirroring on a mirrored grid, grind it in
survival to see each build stage, test collisions, and change *Model Quality* in graphics settings to see LODs
(Medium never shows LOD0 and halves LOD distances; Low quarters them). Model changes need a full game restart.
