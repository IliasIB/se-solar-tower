# Status

**Last updated:** 2026-12-03 (`mwm_build.py` model helper)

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
| Model pipeline on Linux (without SEUT) | ✅ Blender → FBXImporter → Havok filter → MwmBuilder under Wine; the block loads in game with material and collision. `tools/mwm_build.py` runs all four on a `.blend` (tested on a cube, its output not yet in game). SEUT itself not tried | [kb/model-pipeline.md](kb/model-pipeline.md#mwmbuilder-without-seut) |
| CI (`.github/workflows/check.yml`) | ✅ passes on GitHub Actions | |

## Next

1. Load a `mwm_build.py` model in game, ideally an asymmetric one (an L-shape off-centre) to check that the
   collision lines up: the helper exports collision with `bake_space_transform=True` like SEUT; whether the earlier
   hand-built cube did is not recorded.
2. `se_log.py`: also read the `VRageRender-DirectX11_*.log` (missing textures).
3. A Wine-made `.xwm` sound in game.
4. SEUT itself on native Blender (Route B1 in `kb/model-pipeline.md`).

## Not verified yet

- C# templates at runtime: `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` behave as the comments say.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- The Wine statements in `kb/model-pipeline.md` still marked "not verified" (SEUT; whether Havok needs VC++ 2012).
- That the game plays a `.xwm` made by `xWMAEncode` under Wine.
- `se_log.py` on a log with mod errors and stack traces.
- `mwm_build.py` output in game; collision orientation with `bake_space_transform=True`; LODs, build stages,
  subparts and custom materials are not handled by it at all.
