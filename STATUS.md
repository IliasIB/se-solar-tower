# Status

**Last updated:** 2026-12-03 (MDK2 path verified in game)

This is the framework repo's own status. A mod copy gets a fresh one from `templates/copy/STATUS.md`.

## State

| Area | State | Where |
|---|---|---|
| Agent rules, guard hook, skills (`wrap-up`, `new-mod`) | ✅ written; hook tested with `tools/test_guard.sh` | [CLAUDE.md](CLAUDE.md) |
| Knowledge base | ✅ first pass from the wiki, MDK2 and SEUT sources, and the local install | [kb/](kb/README.md) |
| `se_paths.py`, `sbc_find.py`, `check_mod.py` | ✅ tested against the real install and a broken fixture mod | [tools/](tools/README.md) |
| `se_log.py` | ✅ tested on a main-menu log and a world log with a test mod (`--mod`); not yet on a log with a mod exception | [tools/](tools/README.md) |
| `new_project.py`, `framework_sync.py` | ✅ run end to end in a throwaway copy (`init`, `add mod --session`, `add pbscript`; `status`, `pull`) | [tools/](tools/README.md) |
| SBC templates | ✅ pass `check_mod.py --loose --schema` | [templates/](templates/README.md) |
| C# templates | ✅ compile, load and unload in game without errors; behaviour of the error path not exercised | [templates/](templates/README.md) |
| MDK2 build and deploy on Linux | ✅ mod and PB script build, deploy into the Proton prefix and load in game (.NET SDK 9) | [kb/mod-structure.md](kb/mod-structure.md) |
| Model pipeline (SEUT) on Linux | ❌ Wine route not tried | [kb/model-pipeline.md](kb/model-pipeline.md) |
| CI (`.github/workflows/check.yml`) | ◐ first run failed on one shellcheck warning, fixed locally; not re-run (needs a push) | |

## Next

1. The user removes the test deploys `ZZTestMod` and `ZZTestScript` from `<data>/Mods/` and
   `<data>/IngameScripts/local/` (command in the last log entry).
2. Push, so CI re-runs with the shellcheck fix.
3. Try the Wine route for `texconv`/`xWMAEncode`, then SEUT (Route B in `kb/model-pipeline.md`).

## Not verified yet

- C# templates at runtime: `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` behave as the comments say.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- Every Wine statement in `kb/model-pipeline.md` and `kb/assets.md`.
- `ilspycmd` as the Linux decompiler (`kb/tools.md`).
- `se_log.py` on a log with mod errors and stack traces.
