# Testing and debugging

The agent cannot run the game. The loop is: **build and check → the user tests in game → the agent reads the log.**

## The loop

1. `python3 tools/check_mod.py` (content lint) and `dotnet build` in each project (compile, whitelist analyzer,
   deploy into the data folder).
2. The user launches the game, then: Load Game → pick a test world → Edit Settings → Mods, add the local mod (house
   icon) above anything it overrides, and load
   ([wiki: Creating and Uploading Mods](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Creating_And_Uploading_Mods)).
   Keep a dedicated empty creative test world for this.
3. The agent gives a short, concrete test list (what to place, open, grind, check).
4. Afterwards: `python3 tools/se_log.py` shows errors, warnings and mod lines from the newest game log and the
   render log of the same launch.
   `--mod <Name>` narrows to one mod; `--all` prints the whole log.

**Throwaway test mods** (a one-off block to try a tool, not a project of the copy) are built in the session
scratchpad and copied into the data folder's `Mods/` under a name starting with `ZZTest`. The prefix is this
framework's convention, not the game's: it marks them as the agent's to remove once the test is done, with a plain
`rm -r <Mods>/ZZTest<Name>` (the guard hook allows exactly that; CLAUDE.md rule 2). Everything else in `Mods/` is
the user's.

## What needs what to apply

([wiki: Troubleshooting](https://spaceengineers.wiki.gg/wiki/Modding/Troubleshooting))

| Change | Needs |
|---|---|
| Most `.sbc` and script changes | world reload |
| Textures referenced by `.sbc` (icons, transparent materials, LCD textures) | F11 → Reload Textures (no reload needed) |
| Model empties/dummies, collisions, animations | **full game restart** |
| A block's `<Center>` (can break conveyor ports) | full game restart |
| Mod-added EmissiveColors/presets | full game restart; vanilla ones cannot be changed at all |
| Inventory size or constraints | a newly placed block (saved per block) |
| Some planet elements | respawning the planet |
| `.sbc` with a `B5` binary cache (prefabs, blueprints) | delete the cache file |
| After any error that returned to the main menu | full game restart: script hooks stay attached |

The [Reload Definitions](https://steamcommunity.com/workshop/filedetails/?id=2366234777) mod reloads definitions
in a running world for quicker iteration.

## In-game diagnostics

([wiki: Debug Views](https://spaceengineers.wiki.gg/wiki/Modding/Debug_Views))

| Key | Shows |
|---|---|
| **F11** (offline world) | Debug draw (model dummies, mount points, physics primitives), Reload textures/models, export clipboard as prefab, and the **loading error log**: definition errors and C# compile errors. Not everything the log file has |
| Shift+F11 | FPS, UPS (must stay ~60), sim speed, CPU/GPU load |
| Ctrl+H | Full-screen performance graph (per-method detail only in the profiler build) |
| Shift+F1 | Performance warnings, including slow mods (the injected profiler; also counts load time) |

The profiler build of the game ships in the Mod SDK (`Bin64_Profile`)
([wiki: Profiling the Game](https://spaceengineers.wiki.gg/wiki/Scripting/Profiling_the_Game)).

## The log

- Path: `<data>/SpaceEngineers_<date>_<time>.log`, one per launch, deleted after 3 days
  ([environment.md](environment.md#paths)). Copy anything you need to keep.
- The renderer writes a second log per launch, `<data>/VRageRender-DirectX11_<date>_<time>.log`, with model and
  texture problems such as `Missing textures for part(s) … in model …` (verified here; vanilla models produce a
  few dozen of these). Its name carries the same launch time as the main log's, about a second later (verified
  here). A model texture missing from a mod gives `Texture does not exist:`, `Could not load texture:` and
  `Missing or invalid texture:` lines, and they name the path in the **game's** `Content/`, the last place the game
  looked, not the mod's (verified here); the texture renders black. Other render messages (decompiled
  `VRage.Render11.dll`): `Mesh asset … missing`, `<channel> texture '…' should be <format>`,
  `Error while loading texture`. `tools/se_log.py` reads both logs and only counts the vanilla
  `Missing textures for part(s)` lines.
- A local content-only mod that loaded shows the same mod-list line and `Loading cube block:
  MyObjectBuilder_<Type>/<SubtypeId>` for each block it defines (verified here, game version 01_211_019).
- A local MDK2 mod that loaded shows `Id = Steam:0, Filename = '<Project>', Name = '<Project>'` in the world's mod
  list, `Script loaded: <Project>_<Project>, Version=0.0.0.0` and `Registered modules from: <Project>_<Project>`
  when its C# compiled, and `Script unloaded: <Project>_<Project>` on world exit. Using a PB script from Browse
  Scripts logs `MyGuiBlueprintScreen_Reworked - CopyToClipboard <Name>`. Verified here with a test mod on game
  version 01_211_019 (the log's `App Version` line). That a missing `Script loaded` line means a compile failure is
  not verified.
- Exceptions are logged as `Exception occurred: <Type>: <Message>` followed by `at …` lines; the `at` lines often
  name the mod or its classes ([wiki: Troubleshooting](https://spaceengineers.wiki.gg/wiki/Modding/Troubleshooting)).
- Look up the exception and the first `at` frame on
  [Known solutions to crashes or errors](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Known_Solutions_to_crashes_or_errors).
  It is organised by area (game, generic modding, block, render, voxel, mod script) and titled
  `<Exception> / <Method>`, e.g. `MOD_CRITICAL_ERROR / LOADED ONLY n/6 PHASES` (missing `Data/` folder),
  `NullReferenceException / MyBlockVariantGroup.ResolveBlocks`, `Fatal error compiling / …`.
- Help, when stuck: Keen's Discord, `#modding-programming` (C#) or `#modding-art-sbc` (SBC, assets); send the
  whole log.

## Multiplayer

All clients and the server run mod scripts. Singleplayer hides most sync bugs: test networking with a hosted game
or a local dedicated server before publishing. Packet code that always sends to the server works in singleplayer
too, which makes the serialization path testable
([wiki: Save and Sync](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Save_and_Sync)).
THDigi's examples include a "Fast Solo DS Testing" setup (not reviewed).
