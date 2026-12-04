# tools

Reusable helpers for agents and humans working in this repo or a mod copy. One-off scripts belong in the session
scratchpad, not here. Every tool gets a row below. Python 3 standard library only (plus one POSIX shell test); read-only unless the row says
otherwise. Each has `--help` with the details.

| Tool | What it does | Usage |
|---|---|---|
| `se_paths.py` | Finds the game install, its Proton prefix and data folder (`Mods/`, `IngameScripts/local/`, logs). Imported by the other tools. Overrides: `SE_GAME_DIR`, `SE_DATA_DIR` | `python3 tools/se_paths.py [--json \| --get data_dir]` |
| `sbc_find.py` | Finds vanilla (or mod) definitions by type/subtype/text and prints them, a ready `.sbc` (`--wrap`), or a diff of a mod's overrides against current vanilla (`--diff`) | `python3 tools/sbc_find.py --subtype LargeBlockSmallGenerator [--wrap]` |
| `check_mod.py` | Lints mod content: `.sbc` case, XML, duplicate list elements and IDs, `.mwm` under `Models/`, `Data/` present, asset paths (also textures, LODs and geometry files referenced inside `.mwm` files, read with `mwm_info.py`; an unreadable `.mwm` is an error), SubtypeId prefix, `{LOC:}` keys, thumbnail limits, `modinfo.sbmi` kept in git; `--schema` validates with `xmllint` (downloads the XSD once into `tools/.cache/`) | `python3 tools/check_mod.py [project…] [--schema] [--strict]`; `--loose templates/sbc` |
| `se_log.py` | Problems (and `--mod` lines) from the newest game log, with stack traces, and from the render log of the same launch (vanilla missing-texture noise only counted) | `python3 tools/se_log.py [--mod <Name>] [--list \| --all]` |
| `new_project.py` | **Writes files.** `init`: turns a framework copy into a mod (MOD.md, README.md, STATUS.md, fresh log). `add mod\|pbscript <Name>`: MDK2 project via `dotnet new` + Linux `mdk.local.ini`. `local-ini <Name>`: rewrite that file on a new PC | `python3 tools/new_project.py init --name "X" --prefix ABC` |
| `framework_sync.py` | Compares framework-owned paths between a mod copy and the framework; `pull`/`push` copy them (**writes only with `--apply`**; `push` writes into the framework repo, only when the user asks) | `python3 tools/framework_sync.py status` |
| `test_guard.sh` | Feeds sample commands to `.claude/hooks/guard.sh` and checks each is blocked or allowed. Add a case with every hook change | `sh tools/test_guard.sh` |
| `mwm_build.py` | **Writes files.** Builds a `.mwm` from a `.blend` on Linux without SEUT: Blender export, FBXImporter, Havok filter, MwmBuilder under Wine. Rigid-body meshes become collision, material names must be vanilla materials; `Main`/`LOD<n>`/`BS<n>` collections give LODs and build stages, `subpart_` empties subparts (`--subpart` for the subpart's own model), other empties dummies (checks that `_section` meshes sit under one root object and that `highlight` names exist); other material names are custom materials whose images texconv converts into `--textures`. A `MountPoints` collection of flat meshes on the block's faces becomes a printed `<MountPoints>`; it also prints `<Size>` and `<MirroringX/Y/Z>` worked out from the model (`--grid small` for small grid). `--icon X.dds` renders the block icon as vanilla frames it (`--icon-only` for just that). `--sbc X.sbc --like <vanilla SubtypeId>` writes a starter block definition: that vanilla block with the model's fields filled in (an existing file is kept). Downloads MwmBuilder, FBXImporter and SEUT's `default.hko` once into `tools/.cache/` (pinned, SHA-256 checked). Verified in game on a test cube, an off-centre L-shape, rotated/parented colliders, a block with LODs, build stages and a subpart, custom materials, and interaction/conveyor dummies with a highlight, mountpoints on a 1×1×2 block, and mirroring on a corner block, and a starter `.sbc` copied from a vanilla cargo container (inventory, conveyor ports, terminal) | `python3 tools/mwm_build.py --check`; `python3 tools/mwm_build.py art/X.blend --out <Project>/Content/Models/…` |
| `mwm_info.py` | Prints what a `.mwm` holds: version, bounds, mesh parts with material, technique and textures (following a vanilla model's `GeometryDataAsset` to its `_LOD0` file), sections, dummies (position, box size, custom data without exporter noise; `--matrix`), LODs; marks referenced models it cannot find as the game would look for them. Parses all 24 136 new-format vanilla models | `python3 tools/mwm_info.py <file.mwm> [--only dummies] [--json]` |
| `check_links.py` | Every relative Markdown link resolves to a file and heading (from `citadel`) | `python3 tools/check_links.py` |

## Conventions

- **Read-only by default.** A tool that writes says so here and in its `--help`.
- **Paths come from `se_paths.py`**, never hard-coded: the game may be in another Steam library or on another PC.
- **Do not pipe long output into `head`** when the exit code matters; redirect to a file in the scratchpad instead.
- `tools/.cache/` (the XSD, the model tools) is git-ignored and safe to delete.
