# Status

**Last updated:** 2026-12-04 (framework feature-complete; first real mod copy made and verified)

This is the framework repo's own status. A mod copy gets a fresh one from `templates/copy/STATUS.md`.

## State

| Area | State | Where |
|---|---|---|
| Agent rules, guard hook, skills (`wrap-up`, `new-mod`) | ✅ written; hook tested with `tools/test_guard.sh` | [CLAUDE.md](CLAUDE.md) |
| Knowledge base | ✅ first pass from the wiki, MDK2 and SEUT sources, and the local install | [kb/](kb/README.md) |
| `se_paths.py`, `sbc_find.py`, `check_mod.py` | ✅ tested against the real install and a broken fixture mod | [tools/](tools/README.md) |
| `se_log.py` | ✅ tested on a main-menu log, a world log with a test mod (`--mod`), and a render log with a missing mod texture; not yet on a log with a mod exception | [tools/](tools/README.md) |
| `new_project.py`, `framework_sync.py` | ✅ run end to end in a throwaway copy (`init`, `add mod --session`, `add pbscript`; `status`, `pull`) | [tools/](tools/README.md) |
| SBC templates | ✅ pass `check_mod.py --loose --schema` | [templates/](templates/README.md) |
| C# templates | ✅ compile, load and unload in game without errors; behaviour of the error path not exercised | [templates/](templates/README.md) |
| MDK2 build and deploy on Linux | ✅ mod and PB script build, deploy into the Proton prefix and load in game (.NET SDK 9) | [kb/mod-structure.md](kb/mod-structure.md) |
| Texture/audio tools under Wine | ✅ `texconv` icon shows in game; an `xWMAEncode` `.xwm` plays from a Sound Block | [kb/model-pipeline/textures-audio.md](kb/model-pipeline/textures-audio.md) |
| Model pipeline on Linux (without SEUT) | ✅ Blender → FBXImporter → Havok filter → MwmBuilder under Wine; the block loads in game with material and collision. `tools/mwm_build.py` runs all four on a `.blend`; its off-centre L-shape and rotated/parented colliders load in game with collision in place, and LODs, build stages, subparts, custom materials (texconv-converted), interaction areas, conveyor ports, highlight sections, printed mountpoints (also per build stage) and mirroring, the rendered icon and the starter `.sbc` work. SEUT does not export on Linux without code changes; its features go into `mwm_build.py` instead | [kb/model-pipeline.md](kb/model-pipeline.md) |
| `mwm_import.py` | ✅ vanilla industrial refinery imported, edited (stairs removed in all 13 models) and rebuilt; loads and works in game as a new block, made in a real mod copy | [tools/](tools/README.md) |
| `mwm_info.py` | ✅ parses all 24 136 new-format vanilla models (triangle totals agree), `mwm_build.py` output, a corrupt file; `check_mod.py` uses it for `.mwm` references; vertex/index reading used by `mwm_build.py` mirroring | [tools/](tools/README.md) |
| CI (`.github/workflows/check.yml`) | ✅ passes on GitHub Actions | |

## Next

Nothing planned: the framework has every feature needed to make mods (decided with the user on 2026-12-04). Improve
it from real mods, via *Upstream* in each copy's `STATUS.md`.

## Not verified yet

- C# templates at runtime: `ModCrashedException`, `MyLog.WriteLineAndConsole` and `MarkForClose` behave as the comments say.
- Session/game logic facts taken from THDigi's example comments (`kb/mod-scripting.md`).
- The Wine statements in `kb/model-pipeline/` still marked "not verified" (SEUT; whether Havok needs VC++ 2012).
- `se_log.py` on a log with mod errors and stack traces.
- MwmBuilder reversing one mesh part's normals (`kb/model-pipeline/mwmbuilder.md`): cause unknown, effect in game
  not looked at separately; `mwm_build.py` warns about it.
- `mwm_build.py`: custom materials with techniques other than MESH not tried (vanilla DECAL_CUTOUT, ALPHA_MASKED
  and GLASS materials built and loaded fine). Icon render: tested only on
  vanilla materials and the default Blender material; a custom material with image textures not rendered.
- A local mod folder whose name contains `models` breaks its LOD references (read from the decompiled resolver,
  `kb/assets.md#how-assets-are-referenced`).
- Airtightness rules in `kb/sbc.md#airtightness` (from decompiled code, not tested in game).
- Interaction-area types other than `terminal`, `conveyor`, `inventory`, and `small` conveyor ports
  (`kb/assets.md#dummies-the-game-reads`).
