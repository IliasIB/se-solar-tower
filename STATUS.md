# Status

**Last updated:** 2026-12-03 (framework scaffolded)

This is the framework repo's own status. A mod copy gets a fresh one from `templates/copy/STATUS.md`.

## State

| Area | State | Where |
|---|---|---|
| Agent rules, guard hook, skills (`wrap-up`, `new-mod`) | ✅ written; hook tested with `tools/test_guard.sh` | [CLAUDE.md](CLAUDE.md) |
| Knowledge base | ✅ first pass from the wiki, MDK2 and SEUT sources, and the local install | [kb/](kb/README.md) |
| `se_paths.py`, `sbc_find.py`, `check_mod.py` | ✅ tested against the real install and a broken fixture mod | [tools/](tools/README.md) |
| `se_log.py` | ◐ written; no game log exists yet to test on | [tools/](tools/README.md) |
| `new_project.py`, `framework_sync.py` | ◐ written; not run end to end | [tools/](tools/README.md) |
| SBC templates | ✅ pass `check_mod.py --loose --schema` | [templates/](templates/README.md) |
| C# templates | ❌ not compiled yet | [templates/](templates/README.md) |
| MDK2 build and deploy on Linux | ❌ not verified (needs the .NET SDK) | [kb/environment.md](kb/environment.md) |
| Model pipeline (SEUT) on Linux | ❌ Wine route not tried | [kb/model-pipeline.md](kb/model-pipeline.md) |
| CI (`.github/workflows/check.yml`) | ◐ written; no remote yet, never run | |

## Next

1. The user installs the .NET SDK (`sudo dnf install dotnet-sdk-10.0`) and launches Space Engineers once, so the
   data folder in the Proton prefix exists.
2. Verify the MDK2 path end to end in a throwaway copy: `new_project.py init` → `add mod X --session` and
   `add pbscript Y` → `dotnet build` → files land in `<data>/Mods/X` and `<data>/IngameScripts/local/Y` → the mod
   shows in the game's mod list and loads → `se_log.py` reads the log. Compile `templates/cs/BlockLogic.cs` too.
3. Try `framework_sync.py status/pull` from that copy.
4. Try the Wine route for `texconv`/`xWMAEncode`, then SEUT (Route B in `kb/model-pipeline.md`).

## Waiting on the user

- .NET SDK install and first game launch (above).
- Whether to add a GitHub remote.

## Not verified yet

- Data folder location under Proton (`kb/environment.md`): derived from Proton's standard layout, folder not
  created yet.
- MDK2 behaviour on Linux: packing layout, `donotclean`, `mdk.local.ini` paths (`kb/mod-structure.md`).
- C# templates compile; `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` usage as written.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- Every Wine statement in `kb/model-pipeline.md` and `kb/assets.md`.
- `ilspycmd` as the Linux decompiler (`kb/tools.md`).
- Log line formats that `se_log.py` filters on.
