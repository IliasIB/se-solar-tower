# Status

**Last updated:** 2026-12-03 (Wine-built .mwm with material and collision)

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
| Texture/audio tools under Wine | ✅ `texconv`, `xWMAEncode` run in a fresh prefix; outputs not loaded in game | [kb/model-pipeline.md](kb/model-pipeline.md#textures-and-audio-without-seut) |
| Model pipeline (SEUT) on Linux | 🟡 Blender (stock exporter) → FBXImporter → Havok filter → MwmBuilder all run under Wine: `.mwm` with material and collision, without SEUT; not loaded in game; SEUT itself not tried | [kb/model-pipeline.md](kb/model-pipeline.md) |
| CI (`.github/workflows/check.yml`) | ✅ passes on GitHub Actions | |

## Next

1. Load the Wine-built cube in game: a test mod with one block using it (and a texture and sound made under Wine).
2. If it loads: a `tools/` helper that runs the four steps (Blender export, FBXImporter, filter manager,
   MwmBuilder) for a `.blend`.
3. SEUT itself on native Blender (Route B1 in `kb/model-pipeline.md`).

## Not verified yet

- C# templates at runtime: `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` behave as the comments say.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- The Wine statements in `kb/model-pipeline.md` still marked "not verified" (SEUT; whether Havok needs VC++ 2012).
- That the game loads a `.mwm` built by MwmBuilder under Wine Mono.
- That the game loads a `.dds`/`.xwm` made by `texconv`/`xWMAEncode` under Wine.
- `se_log.py` on a log with mod errors and stack traces.
