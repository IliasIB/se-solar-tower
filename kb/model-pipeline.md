# Model pipeline: Blender to `.mwm`

The standard way to make a model is Blender with the **SEUT** add-on
([wiki: SEUT](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities)), which drives the
Windows tools that build `.mwm` files. **None of that pipeline is supported on Linux.** This page has the supported
(Windows) route and an experimental Wine route. **Nothing on this page has been verified on this machine.**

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
  `export WINEPREFIX=~/.local/share/se-modding/wine`.
- Initialise it once with Mono/Gecko prompts suppressed: `WINEDLLOVERRIDES="mscoree,mshtml=" wineboot -i`. Several
  tools are .NET Framework programs (MwmBuilder, SEIconStudio); they may need `winetricks dotnet48`.
- In the agent's sandbox, `wine` hung and `wineboot` was not on `PATH` (checked 2026-12-03). Run these in your own
  terminal.

## Textures and audio without SEUT

Single-file conversions are a smaller Wine target than the whole pipeline (not verified):

```sh
SE=~/.local/share/Steam/steamapps/common/SpaceEngineers
wine "$SE/Tools/TexturePacking/Tools/texconv.exe" -nogpu -ft DDS -f BC7_UNORM_SRGB -sepalpha -sRGB -y -o out/ in_cm.png
wine "$SE/Tools/xWMAEncode.exe" in.wav out.xwm
```

Native Linux alternatives, also not verified for SE: AMD Compressonator's CLI (BC7 encoding) for textures, and
plain `.wav` (no conversion needed) for sounds ([assets.md](assets.md#sounds)).

## Checking a model in game

From the [Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block):
place it in creative (textures, colour, skins), check mountpoints and mirroring on a mirrored grid, grind it in
survival to see each build stage, test collisions, and change *Model Quality* in graphics settings to see LODs
(Medium never shows LOD0 and halves LOD distances; Low quarters them). Model changes need a full game restart.
