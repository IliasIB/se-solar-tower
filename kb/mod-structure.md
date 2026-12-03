# Mod structure

What the game expects on disk, and how this framework's project layout maps onto it.

## A mod folder, as the game sees it

A local mod is a folder in the data folder's `Mods/` ([environment.md](environment.md#paths)). The folder name is
the mod's name in the mod list. Source: [wiki: Creating and Uploading Mods](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Creating_And_Uploading_Mods)
unless noted.

```text
<ModName>/
├── Data/                       required, even if empty, or the mod fails to load
│   ├── *.sbc                   any names, any subfolders; all are loaded
│   ├── Localization/           MyTexts*.resx + MyTexts*.sbl (optional)
│   └── Scripts/<ModName>/      C# sources (optional); exactly one folder directly in Scripts/
├── Models/                     .mwm files must be somewhere under a folder named Models
├── Textures/                   .dds/.png (icons, model textures, LCD textures); any layout
├── Audio/                      .wav/.xwm (any layout; referenced by audio definitions)
├── thumb.png / thumb.jpg       Workshop/mod.io preview image
└── modinfo.sbmi                created on first publish; links the folder to its Workshop/mod.io item
```

Rules behind it:

- **`Data/` is mandatory.** Without it the mod fails with `LOADED ONLY n/6 PHASES`
  ([wiki: Known solutions](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Known_Solutions_to_crashes_or_errors)).
- **Every `.sbc` under `Data/` is loaded**, recursively; file names do not matter, only content
  ([sbc.md](sbc.md)). The extension must be lower-case `.sbc`.
- **Scripts:** every file or folder directly in `Data/Scripts/` compiles as a **separate assembly**, so keep exactly
  one folder there, named like the mod. That folder name is also the assembly name and the storage folder name
  (`<workshopId>.sbm_<FolderName>`) ([wiki: Mod Programming Intro](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Intro)).
- **Models:** the game finds the mod root by cutting the model path at the first folder named `models`
  (case-insensitive, from the left). A `.mwm` outside a `Models/` folder loses its textures and LODs
  ([wiki: Models](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Models)).
- **Asset paths are relative to the mod root**, falling back to the game's `Content/` ([assets.md](assets.md)).
- **`modinfo.sbmi`** holds the Workshop/mod.io IDs. Without it, publishing creates a *new* item instead of updating
  the old one. A `metadata.mod` file may also appear; it is unused ([publishing.md](publishing.md)).
- Never ship source files (`.blend`, `.csproj`, `.git/`) inside the mod folder: everything in it is uploaded.

## The framework's project layout

A mod copy holds the source; MDK2 packs and deploys the game-facing folder on `dotnet build`. The deployed folder
is a build output: do not edit it, and do not rely on anything existing only there.

```text
<repo>/                         a mod copy of this framework
├── MOD.md, README.md, STATUS.md, log/
├── art/                        source assets, never deployed
└── <ProjectName>/              MDK2 mod project (tools/new_project.py add mod <ProjectName>)
    ├── <ProjectName>.csproj    MDK2 packages: ModAnalyzers, ModPackager, References
    ├── mdk.ini                 project settings (committed)
    ├── mdk.local.ini           this machine's binarypath/output (git-ignored, written by new_project.py)
    ├── *.cs                    C# anywhere in the project (not under Content/) → Data/Scripts/<ProjectName>/
    ├── thumb.png               → thumb.png
    └── Content/                copied as-is into the mod root (the leading Content/ is dropped)
        ├── Data/*.sbc
        ├── Models/  Textures/  Audio/
        └── modinfo.sbmi        copy it here after the first publish, so it lives in git
```

How MDK2 packs a mod (MDK2 source: `Mod/Pack/*`; build and deploy verified here with ModPackager 2.2.10 on
.NET SDK 9, by building a test project and listing the output folder; loading in game not verified yet):

- Output folder: `<output>/<ProjectName>`, where `output` comes from `mdk.local.ini`. The project name is
  therefore the mod's folder name, and its Workshop identity once published.
- Content: every file under `Content/` goes to the same relative path in the output.
- Code: `.cs` files are written to `Data/Scripts/<ProjectName>/`. MDK2 warns if the project itself contains a
  `Data/Scripts` folder, so never create one by hand in an MDK2 project.
- Project-root files: MDK2 also packs `mdk.ini` and `mdk.local.ini` unless `ignores=` in `mdk.ini` lists them
  (verified here). `mdk.local.ini` holds the PC's absolute paths and would be published with the mod.
  `tools/new_project.py add mod` adds both to `ignores=`; `tools/check_mod.py` reports a project that lacks them.
- `mdk.meta`: a marker file MDK2 writes into the output folder to recognise it as its own; it is meant to stay.
- Empty folders under `Content/` are not deployed, and git does not keep them either (verified here).
- Clean: the output folder is cleaned before each pack, except paths matching `donotclean` in `mdk.ini`
  (`metadata.mod,modinfo.sbmi` by default).
- Branch channels: `[mdk-branch:<branch>]` sections in `mdk.ini` pack to a different folder name on that git
  branch (e.g. `<ProjectName>.Alpha`), for a separate test Workshop item. If they are configured and the branch
  cannot be determined, MDK2 aborts.

A PB script project (`tools/new_project.py add pbscript <Name>`) is different: MDK2 merges all `.cs` files into
one script file (written as lower-case `script.cs` by PbPackager 2.2.10; whether the game finds it under Proton is not
verified) and writes it to `<output>/<Name>/` in `IngameScripts/local`. See [pb-scripting.md](pb-scripting.md).

## Load order and dependencies

- Mods load **from the bottom of the world's mod list to the top**: the top mod has the last word when two mods
  define the same definition ID ([wiki: Creating and Uploading Mods](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Creating_And_Uploading_Mods)).
- A Workshop **dependency loads after the mod that depends on it**. To override another mod's definitions, do not
  declare it a dependency; tell players to put it below yours instead
  ([wiki: Modifying Mods by Other Creators](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Modifying_Mods_by_Other_Creators)).
- To reference another mod's assets without copying them, prefix the path with `..\<workshopId>\`, e.g.
  `..\12345678\Models\FancyThruster.mwm`. LODs work this way too (same source).
- Script mods cannot be patched from outside; ask the author ([same source](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Modifying_Mods_by_Other_Creators)).

## Localization

Text can live in `Data/Localization/MyTexts.resx` plus `MyTexts.sbl` (and `MyTexts.<lang>.resx`/`.sbl` per
language) instead of in the `.sbc`. In mods the reference must be wrapped: `<DisplayName>{LOC:DisplayName_X}</DisplayName>`
(vanilla does not need the wrap). Known bug: a modded block on the toolbar shows its key instead of its name after a
reload; the alternative is SISK's localization loader script, without the `.sbl`
([wiki: Localization](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Localization)). The `.resx`/`.sbl`
starter files are linked from that page; the game's own `Content/Data/Localization/MyTexts*.resx` shows the format.
