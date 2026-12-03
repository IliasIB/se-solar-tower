# Status

**Last updated:** 2026-12-03 (SEUT's FBXImporter runs under Wine)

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
| Model pipeline (SEUT) on Linux | 🟡 MwmBuilder builds a `.mwm` with materials under Wine Mono; FBXImporter (collision step 2 of 3) runs; Havok filter manager not installed; not loaded in game; flatpak Blender cannot reach Wine | [kb/model-pipeline.md](kb/model-pipeline.md) |
| CI (`.github/workflows/check.yml`) | ✅ passes on GitHub Actions | |

## Next

1. Havok collision under Wine: install Havok Content Tools 2013 (x64) in the framework prefix (the user's call:
   the wiki links only a Google Drive copy), run the filter manager on FBXImporter's `.hkt`; a rigid-body shape in
   the FBX needs SEUT's exporter.
2. Load the Wine-built cube in game as a block model, together with a texture and a sound made under Wine.
3. Native Blender + SEUT (Route B1 in `kb/model-pipeline.md`).

## Not verified yet

- C# templates at runtime: `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` behave as the comments say.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- The Wine statements in `kb/model-pipeline.md` still marked "not verified" (SEUT, Havok).
- That the game loads a `.mwm` built by MwmBuilder under Wine Mono.
- That the game loads a `.dds`/`.xwm` made by `texconv`/`xWMAEncode` under Wine.
- `se_log.py` on a log with mod errors and stack traces.
