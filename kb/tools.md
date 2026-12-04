# Tools

What exists for Space Engineers modding, what this framework uses, and whether it works on Linux. The community list
is on the [wiki: Modding Tools](https://spaceengineers.wiki.gg/wiki/Modding/Tools) (and
[PB tools](https://spaceengineers.wiki.gg/wiki/Scripting/Tools)); this page only covers tools relevant to the
framework. Nothing on those lists is vetted: the wiki itself warns that programs and plugins have wide system access.

**Status:** *used* = part of the framework's workflow; *optional* = documented, not required; *Windows* = Windows-only.

## Building and code

| Tool | What it does | Linux | Status |
|---|---|---|---|
| [MDK2](https://github.com/malforge/mdk2) (`Mal.Mdk2.*` NuGet packages + `dotnet new` templates) | Project templates for **mods** (`mdk2mod`) and **PB scripts** (`mdk2pbscript`); game references; whitelist analyzers; packs and deploys on `dotnet build`; PB minifier | native, needs explicit paths ([environment.md](environment.md)) | used |
| .NET SDK 9 or 10 | Runs MDK2 | native (`dotnet-sdk-10.0`) | used |
| MDK Hub | GUI to create/configure MDK2 projects | AppImage | optional (the framework uses `tools/new_project.py` instead) |
| VS Code + C# Dev Kit, or JetBrains Rider | C# IDE with IntelliSense and the MDK2 analyzers | native | optional |
| [ilspycmd](https://github.com/icsharpcode/ILSpy) / ILSpy, dnSpy | Decompile the game's `Bin64/*.dll` to learn how something works (the game code is not obfuscated) ([wiki: Exploring game code](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Programming/Exploring_the_game_code)) | ilspycmd native (see below); dnSpy Windows | optional, verified |
| [ModAPI docs (official)](https://keensoftwarehouse.github.io/SpaceEngineersModAPI/api/index.html), [ModAPI docs (community)](https://malforge.github.io/spaceengineers/modapi/) | API reference. Official one is incomplete; neither lists the whitelisted .NET types | web | used |

**ilspycmd on .NET SDK 9** (verified here, SDK 9.0.124, Fedora): the latest ilspycmd (11.x) refuses to install
(`Format version is higher than supported … Update your SDK`). Version 9.1 installs but targets .NET 8, so it needs
roll-forward to the 9.0 runtime:

```sh
dotnet tool install -g ilspycmd --version 9.1.0.7988
export DOTNET_ROLL_FORWARD=Major
~/.dotnet/tools/ilspycmd -p -o <outdir> <assembly.dll>           # whole assembly as a project
~/.dotnet/tools/ilspycmd -t <Namespace.Type> <assembly.dll>      # one type to stdout
```

Decompiling `VRage.Game.dll` takes a few minutes. To find which assembly uses a member, `grep -la <name>
Bin64/*.dll` works: an assembly that references a field or method by name carries that name in its metadata.

## SBC and content

| Tool | What it does | Linux | Status |
|---|---|---|---|
| `tools/sbc_find.py` | Finds a vanilla definition by type/subtype and prints it, to copy into a mod | native | used |
| `tools/check_mod.py` | Lints a mod's content: extensions, XML, duplicate IDs, missing assets (also inside `.mwm`), layout, thumbnail | native | used |
| `tools/mwm_build.py` | Builds a `.mwm` from a `.blend` without SEUT: Blender export, FBXImporter, Havok filter, MwmBuilder; also prints `<Size>`, `<Mirroring…>`, `<MountPoints>`, renders the block icon and writes a starter block `.sbc` from a vanilla one ([procedures.md](procedures.md#build-a-model-on-linux)) | through Wine | used; output loads in game (model, material, off-centre, rotated and parented collision, LODs, build stages, subparts, custom materials, mountpoints, mirroring, icon, starter `.sbc`) |
| `tools/mwm_import.py` | Reads vanilla (or any) `.mwm` models into a `.blend` for `mwm_build.py`, to base a model on a vanilla one: mesh, UVs, normals, materials, sections, dummies, LODs, build stages; not collision ([procedures.md](procedures.md#base-a-model-on-a-vanilla-one)) | native (Blender) | used; a rebuilt industrial refinery loads in game |
| `tools/mwm_info.py` | Prints a `.mwm`'s parts, materials, sections, dummies and LODs, to check a built model or study a vanilla one | native | used |
| [unofficial-keen-schemas](https://github.com/Equinox-/unofficial-keen-schemas) | XSD for `.sbc`: completion and wiki docs in the editor; `check_mod.py --schema` validates against it | native (any XSD-aware editor, `xmllint`) | used. Three quirks, verified here: the published file uses an undefined type `guid`, so xmllint only compiles it after `check_mod.py` patches its cached copy; and `<Definition>` elements are typed `anyType`, so a block without `xsi:type` is not validated at all. And it rejects (checked on vanilla `CubeBlocks_Interiors.sbc`) the `Subtype`/`Count` attributes of `<Component>` in a block's `<Components>`, which the game itself uses; `check_mod.py` drops those messages |
| VS Code [XML extension](https://marketplace.visualstudio.com/items?itemName=redhat.vscode-xml) (redhat) | XML editing with schema support | native | optional |
| [Reload Definitions](https://steamcommunity.com/workshop/filedetails/?id=2366234777) (mod) | Reload definitions in a running world | in-game | optional |
| [ModAdjusterV2](https://steamcommunity.com/workshop/filedetails/?id=3017795356) (mod) | Partial SBC edits via `.xml` instead of full overrides | in-game | optional, adds a dependency |

## Assets

| Tool | What it does | Linux | Status |
|---|---|---|---|
| Blender 4.x/5.x | Modelling | native | used for models |
| [SEUT](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities) (Blender add-on) | Model workflow, export to `.mwm`, mountpoints, mirroring, collisions, icons, planets | **Windows** (wontfix for Linux) | used, via Windows or Wine, see [model-pipeline.md](model-pipeline.md) |
| Havok Content Tools 2013 | Collision `.hkt` generation, called by SEUT | **Windows** | used by SEUT |
| `MwmBuilder.exe` (`<install>/Tools/VRageEditor/Plugins/ModelBuilder/`) | `.fbx` + `.xml` + `.hkt` → `.mwm` | **Windows** | used by SEUT |
| `texconv.exe`, `texassemble.exe` (`<install>/Tools/TexturePacking/Tools/`) | Images ↔ `.dds` (BC7 etc.) | **Windows**; runs under Wine (verified, [model-pipeline/textures-audio.md](model-pipeline/textures-audio.md)) | optional |
| `xWMAEncode.exe`, `AdpcmEncode.exe` (`<install>/Tools/`) | `.wav` ↔ `.xwm`; PCM ↔ ADPCM. Use only the game's copy | **Windows**; `xWMAEncode` runs under Wine (verified, [model-pipeline/textures-audio.md](model-pipeline/textures-audio.md)) | optional (`.wav` needs no conversion) |
| `SEIconStudio.exe` (`<install>/Tools/SEIconStudio/`) | Renders block icons, batch, supports mods | **Windows** | optional (`tools/mwm_build.py --icon` renders icons on Linux) |
| VRageEditor (`ModelViewer.bat`, `AnimationController.bat`, `BehaviorTree.bat`, `VisualScripting.bat`) | View `.mwm`; edit animation controllers, bot behaviour trees, scenarios | **Windows** | optional |
| GIMP, Audacity (2.0.6–2.4.2 per the wiki; latest "not recommended") | Image and audio editing | native | optional |
| Space Engineers Mod SDK (Steam → Tools) | Source `.fbx`/`.hkt`/`.xml` for vanilla and DLC models, the tools above, and a profiling build of the game | install via Steam; contents are Windows tools | needed for SEUT imports and profiling; not installed |

Official tool details: [wiki: Official Tools](https://spaceengineers.wiki.gg/wiki/Modding/OfficialTools).

## Publishing and saves

| Tool | What it does | Linux | Status |
|---|---|---|---|
| In-game Mods screen | Publish and update mods (Steam Workshop and mod.io) | via Proton | used, by the user only |
| [SEWorkshopTool](https://github.com/Gwindalmir/SEWorkshopTool) | Command-line publishing, bulk, thumbnail updates | **Windows**, needs the game | not used |
| [SEToolbox](https://github.com/mmusu3/SEToolbox) | Save editor | **Windows** | not used |

## Not used

- **Plugins** (Mod Debug Build, Plugin Reloader, MDK-Debug, ScriptDev, Particle Editor): need a plugin loader,
  which is shut down, and are unsupported by Keen ([overview.md](overview.md)).
- **A third-party Claude Code SE skill** is listed on the wiki. It was not reviewed or imported; this framework is
  the knowledge source for agents here.
