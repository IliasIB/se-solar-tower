# Environment: the game on Linux

Space Engineers 1 is a Windows game. On this machine it runs through **Steam Proton**, which changes where things are.
Every Windows path in the wiki (`%APPDATA%\SpaceEngineers`, `C:\Program Files (x86)\Steam\…`) maps to a Linux path
below. `tools/se_paths.py` finds all of these and is the source of truth at runtime; the table is what it found here.

## Paths

Checked on game build 26815036 (Steam app 244850).

| What | Windows (wiki) | Linux (this machine) | State |
|---|---|---|---|
| Game install | `…\steamapps\common\SpaceEngineers` | `<library>/steamapps/common/SpaceEngineers`, where `<library>` is `~/.local/share/Steam` or any extra Steam library (here a second drive) | verified here |
| Game binaries (MDK2 `binarypath`) | `<install>\Bin64` | `<install>/Bin64` | verified here |
| Vanilla definitions (read-only reference) | `<install>\Content\Data` | `<install>/Content/Data` | verified here |
| Official tools | `<install>\Tools` | `<install>/Tools` (Windows `.exe`s) | verified here |
| Proton prefix | n/a | `<library>/steamapps/compatdata/244850/pfx`, in the same library as the game | verified here |
| **Data folder** (`%APPDATA%\SpaceEngineers`) | `C:\Users\<you>\AppData\Roaming\SpaceEngineers` | `<prefix>/drive_c/users/steamuser/AppData/Roaming/SpaceEngineers` | verified here (created on first launch) |
| Local mods | `<data>\Mods\<ModName>` | `<data>/Mods/<ModName>` | verified here |
| Local PB scripts | `<data>\IngameScripts\local\<Script>` | `<data>/IngameScripts/local/<Script>` | verified here |
| Mod/world storage | `<data>\Storage\` and `<world>\Storage\` | same, under the data folder | not verified |
| Logs | `<data>\SpaceEngineers_<yyyyMMdd>_<time>.log` | same, under the data folder | verified here |
| Workshop downloads | `…\steamapps\workshop\content\244850\<id>` | `<library>/steamapps/workshop/content/244850/<id>` | not verified |
| Mod SDK (Steam → Library → Tools) | `…\steamapps\common\SpaceEngineersModSDK` | `<library>/steamapps/common/SpaceEngineersModSDK` | verified here |

Facts behind the table:

- The data folder holds saves, blueprints, PB scripts, local mods and logs. The game writes a new
  `SpaceEngineers_*.log` on every launch and deletes logs older than 3 days
  ([wiki: Support](https://spaceengineers.wiki.gg/wiki/Support#Where_are_My_Log_Files?)).
- The game only looks for local mods in the **data folder's** `Mods/`. The `Content/Mods` folder in the install is
  not used ([wiki: Creating and Uploading Mods](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Creating_And_Uploading_Mods)).
- **MDK2's Linux defaults point to the wrong place for Proton.** MDK2 defaults PB scripts to
  `~/.local/share/SpaceEngineers/IngameScripts/local` and refuses `output=auto` for mods on non-Windows
  (MDK2 source: `ModPacker.cs`, `ScriptPacker.cs`). The game under Proton reads from the prefix. That is why
  `tools/new_project.py` writes explicit `output` and `binarypath` into each project's `mdk.local.ini`.
- Wine gives Windows programs case-insensitive file lookup, so the game itself does not care about path case.
  Linux tools (MDK2, `check_mod.py`, git) do. Keep the case of every path consistent anyway.

## Path overrides

`tools/se_paths.py` reads two environment variables before searching Steam:

| Variable | Overrides |
|---|---|
| `SE_GAME_DIR` | the game install folder |
| `SE_DATA_DIR` | the data folder (the `%APPDATA%\SpaceEngineers` equivalent) |

Use them for a second Steam library, a Windows machine, or a dedicated server.

## What runs where

| Thing | Runs on Linux? | How |
|---|---|---|
| The game | yes | Proton (Steam) |
| Editing `.sbc`, `.cs` | yes | any editor; VS Code or Rider with the schema and MDK2 ([tools.md](tools.md)) |
| Building and deploying C# mods and PB scripts | yes | MDK2 via `dotnet build`, .NET SDK 9 or 10 (Fedora: `sudo dnf install dotnet-sdk-10.0`) |
| Checking a mod's content | yes | `tools/check_mod.py` (+ `xmllint` for schema validation) |
| Decompiling the game to read its code | yes | `ilspycmd` (.NET global tool) on `Bin64/*.dll`. ilspycmd 9.1 targets .NET 8; with only the .NET 9 runtime installed it refuses to start until `DOTNET_ROLL_FORWARD=Major` is set (verified here) |
| Official tools (`texconv`, `xWMAEncode`, `MwmBuilder`, `SEIconStudio`, VRageEditor) | through Wine | `texconv`, `xWMAEncode`, MwmBuilder (on Wine Mono) and Havok's collision tools run under Wine and their output loads in game (verified); SEIconStudio and VRageEditor not tried. See [model-pipeline.md](model-pipeline.md) |
| SEUT (Blender add-on for models) | not supported | Its author closed Linux support as *wontfix*. See [model-pipeline.md](model-pipeline.md) |
| Publishing | yes | from inside the game (Proton); no Linux CLI ([publishing.md](publishing.md)) |

Installed on this machine (checked 2026-12-03): git, gh, Python 3.15, xmllint (libxml2 2.15), Wine 11.22 staging
(runs from the agent's shell), winetricks, protontricks, .NET SDK 9.0.124 with the MDK2 templates, the Mod SDK,
Blender 5.2.4 from Fedora's repository (`/usr/bin/blender`), `ilspycmd` 9.1
([tools.md](tools.md#building-and-code)), Wine Mono 11.3.0 in the framework's Wine prefix.
