# Status

**Last updated:** 2026-12-03 (MDK2 path verified up to deploy)

This is the framework repo's own status. A mod copy gets a fresh one from `templates/copy/STATUS.md`.

## State

| Area | State | Where |
|---|---|---|
| Agent rules, guard hook, skills (`wrap-up`, `new-mod`) | ✅ written; hook tested with `tools/test_guard.sh` | [CLAUDE.md](CLAUDE.md) |
| Knowledge base | ✅ first pass from the wiki, MDK2 and SEUT sources, and the local install | [kb/](kb/README.md) |
| `se_paths.py`, `sbc_find.py`, `check_mod.py` | ✅ tested against the real install and a broken fixture mod | [tools/](tools/README.md) |
| `se_log.py` | ◐ tested on a main-menu log (noise filter tuned); `--mod` not tried on a log with mod lines | [tools/](tools/README.md) |
| `new_project.py`, `framework_sync.py` | ✅ run end to end in a throwaway copy (`init`, `add mod --session`, `add pbscript`; `status`, `pull`) | [tools/](tools/README.md) |
| SBC templates | ✅ pass `check_mod.py --loose --schema` | [templates/](templates/README.md) |
| C# templates | ✅ compile with MDK2 (two missing `using`s fixed); not run in game | [templates/](templates/README.md) |
| MDK2 build and deploy on Linux | ◐ builds and deploys into the Proton prefix (.NET SDK 9); loading in game not tested | [kb/mod-structure.md](kb/mod-structure.md) |
| Model pipeline (SEUT) on Linux | ❌ Wine route not tried | [kb/model-pipeline.md](kb/model-pipeline.md) |
| CI (`.github/workflows/check.yml`) | ◐ first run failed on one shellcheck warning, fixed locally; not re-run (needs a push) | |

## Next

1. **In-game test** (the user): `ZZTestMod` and `ZZTestScript` from this session's throwaway copy are still deployed
   in `<data>/Mods/` and `<data>/IngameScripts/local/`. Start a new offline world with `ZZTestMod` enabled; it must
   load without a crash. Place a programmable block, Edit → Browse Scripts: `ZZTestScript` must be listed and
   compile (it was written as lower-case `script.cs`). Then read the log with `python3 tools/se_log.py --mod ZZTestMod`.
   Afterwards the user removes both test folders.
2. Push, so CI re-runs with the shellcheck fix.
3. Try the Wine route for `texconv`/`xWMAEncode`, then SEUT (Route B in `kb/model-pipeline.md`).

## Not verified yet

- That the game loads an MDK2-deployed mod and finds a lower-case `script.cs` under Proton (`kb/mod-structure.md`).
- C# templates at runtime: `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` behave as the comments say.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- Every Wine statement in `kb/model-pipeline.md` and `kb/assets.md`.
- `ilspycmd` as the Linux decompiler (`kb/tools.md`).
- `se_log.py` on a log with mod errors and stack traces.
