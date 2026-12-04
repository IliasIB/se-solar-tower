# Model pipeline: Blender to `.mwm`

The standard way to make a model is Blender with the **SEUT** add-on
([wiki: SEUT](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities)), which drives the
Windows tools that build `.mwm` files. **None of that pipeline is supported on Linux.** This page has the supported
(Windows) route and an experimental Wine route. On this machine `texconv`, `xWMAEncode`, MwmBuilder and the Havok collision
tools run under Wine, and a block whose model, collision and icon were built that way loads and works in game
(verified here, game version 01_211_019), as do LODs, build stages and subparts. SEUT itself does not export on Linux without changes to its code ([Route B](#route-b-wine-on-linux-experimental)).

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
SEUT itself does not export on Linux as it is (B1).

1. **Blender native + SEUT + Wine.** SEUT 1.2.2-alpha.3 installs and enables in Fedora's Blender 5.2.4 (verified
   here, in a separate Blender profile; it prints Python `SyntaxWarning`s about escape sequences, nothing else).
   It **cannot export on Linux without changes to its code**, even with Wine registered with `binfmt_misc`
   (SEUT source, v1.2.2-alpha.3):
   - Every tool call is `subprocess.check_output(<list>, shell=True)` (`utils/seut_tool_utils.py` `call_tool`,
     `export/seut_export_utils.py` `callTool`). On POSIX that runs only the list's first item as the command and
     hands the rest to the shell, not to the program
     ([Python docs: `subprocess`, Popen `shell`](https://docs.python.org/3/library/subprocess.html#popen-constructor)).
     So MwmBuilder, FBXImporter, the Havok filter and texconv would start with no arguments (verified here: a
     script called that way saw 0 arguments).
   - Paths are built and checked with backslashes. The export check wants `Models\` in the export path
     (`seut_errors.py` `check_export`, `seut_scene.py` `update_export_exportPath`), so a Linux path is refused
     with error E014; `create_relative_path` (`seut_utils.py`), used for texture paths in the model XML, LOD
     references and the `.sbc`'s `<Model>`, looks for `\<folder>\`; the export folder is joined as
     `path + "\\"` (`export/seut_ot_export.py`).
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
| What makes a model look like vanilla: triangle budgets, LODs, bevels, pipe work, accents, decals and their atlases | [model-pipeline/detailing.md](model-pipeline/detailing.md) |

## Checking a model in game

From the [Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block):
place it in creative (textures, colour, skins), check mountpoints and mirroring on a mirrored grid, grind it in
survival to see each build stage, test collisions, and change *Model Quality* in graphics settings to see LODs
(Medium never shows LOD0 and halves LOD distances; Low quarters them). Model changes need a full game restart.
