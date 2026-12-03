# Status

**Last updated:** 2026-12-03 (Wine-built block loads in game)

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
| Texture/audio tools under Wine | ✅ `texconv` icon shows in game; `xWMAEncode` runs, its `.xwm` not tried in game | [kb/model-pipeline.md](kb/model-pipeline.md#textures-and-audio-without-seut) |
| Model pipeline on Linux (without SEUT) | ✅ Blender → FBXImporter → Havok filter → MwmBuilder under Wine; the block loads in game with material and collision. SEUT itself not tried; no helper script yet | [kb/model-pipeline.md](kb/model-pipeline.md#mwmbuilder-without-seut) |
| CI (`.github/workflows/check.yml`) | ✅ passes on GitHub Actions | |

## Next

1. A `tools/` helper that runs the four model steps (Blender export, FBXImporter, filter manager, MwmBuilder) for
   a `.blend`, and a procedure in `kb/procedures.md` for the Linux route. Everything it needs is in
   `kb/model-pipeline.md`; the session's scratch scripts are gone. Inputs on this PC: Havok and Wine Mono are
   installed in `~/.local/share/se-modding/wine`; MwmBuilder (`stolliemods/MWMBuilder` release zip) and
   `FBXImporter.exe` (SEUT's git repo, `tools/`) were only downloaded to the scratchpad, so the helper must fetch
   them (e.g. into the git-ignored `tools/.cache/`).
2. `se_log.py`: also read the `VRageRender-DirectX11_*.log` (missing textures).
3. A Wine-made `.xwm` sound in game.
4. SEUT itself on native Blender (Route B1 in `kb/model-pipeline.md`).

## Waiting on the user

- Remove the test mod: `rm -r "$(python3 tools/se_paths.py --get mods_dir)/ZZTestCube"`

## Not verified yet

- C# templates at runtime: `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` behave as the comments say.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- The Wine statements in `kb/model-pipeline.md` still marked "not verified" (SEUT; whether Havok needs VC++ 2012).
- That the game plays a `.xwm` made by `xWMAEncode` under Wine.
- `se_log.py` on a log with mod errors and stack traces.
