# Decisions

Why the framework is the way it is. Read this before proposing a different design: a decision here is settled
unless the user reopens it. This is one of the two places where dates belong (the other is a mod's `MOD.md`).
Decisions about one particular mod go in that copy's `MOD.md`, not here.

| Date | Decision | Why |
|---|---|---|
| 2026-12-03 | Keep modding knowledge in this repo as Markdown (`kb/`), separate from usable things (`tools/`, `templates/`, `.claude/`) and from per-mod files | The user asked for a sharp split between knowledge and usable. An agent starts every session empty; a KB in git works from any PC |
| 2026-12-03 | The framework repo is also the template: a new mod is a copy of the whole repo, made into a mod by `tools/new_project.py init` | The user chose "copy the whole repo". The KB travels with every mod, so an agent in a mod copy has everything without depending on a sibling checkout |
| 2026-12-03 | Framework-owned paths are synced between copies and the framework with `tools/framework_sync.py` (file copy with review), not git merges | Works for plain copy-paste as well as clones, and never touches mod-owned files. Git merges would conflict on `README.md`/`STATUS.md`/`log/` every time |
| 2026-12-03 | Use the spaceengineers.wiki.gg modding pages as the primary source; summarise and link rather than copy | It is the Keen-endorsed, actively maintained reference (Digi and others). Linking keeps facts checkable and respects its licence |
| 2026-12-03 | Every mod is an **MDK2 mod project**; every PB script an **MDK2 PB project**. One deploy path: `dotnet build` | MDK2 gives game references, the whitelist analyzer, packing into the right folder layout, and works on Linux. SBC-only mods use it too, so there is only one way to deploy |
| 2026-12-03 | Projects are created with MDK2's own `dotnet new` templates, wrapped by `tools/new_project.py` | Upstream keeps the templates and package versions current; the wrapper adds only what Linux and the framework need (explicit paths, content folders, starter code) |
| 2026-12-03 | `mdk.local.ini` sets explicit `binarypath` and `output` (into the Proton prefix) and `interactive=DoNothing`; it is git-ignored | MDK2's Linux defaults point outside the Proton prefix and it refuses `output=auto` for mods on Linux. The file is machine-specific by MDK2's own convention |
| 2026-12-03 | Linux (Fedora, Proton) is the primary platform; the Windows-only model pipeline is documented as Windows-or-Wine, with Wine marked experimental | The user develops on Linux and chose to try Wine; SEUT's author does not support Linux |
| 2026-12-03 | Tools are Python 3 standard library only (plus `xmllint` when present for schema validation) | Nothing to install beyond what Fedora ships; runs in CI unchanged |
| 2026-12-03 | Templates are written for this repo; CC BY-NC-SA example code (THDigi) is linked, not copied | The NC-SA licence would otherwise attach to every mod made from the template |
| 2026-12-03 | Publishing stays a manual, in-game step by the user | It is outward-facing and irreversible in effect (a public Workshop item); there is no supported Linux CLI anyway |
| 2026-12-03 | Agent rules, guard hook and wrap-up skill are adapted from the user's `bachiri-be` and `citadel` repos; KB conventions from `citadel` | Proven setup the user already works with; only the domain-specific parts change |
| 2026-12-04 | SEUT's authoring features (mountpoints, mirroring, icon render, starter `.sbc`) are rebuilt in `tools/mwm_build.py`; SEUT itself is not patched for Linux | SEUT cannot export on Linux without code changes ([model-pipeline.md](model-pipeline.md#route-b-wine-on-linux-experimental)); `mwm_build.py` already replaces its export, and a patch set against an alpha release would need upkeep on every SEUT update. The user chose this |
| 2026-12-04 | The parts library pulls parts from vanilla models (DLC included) where vanilla has them, instead of recreating them in code; this replaces the recreate-not-copy choice | The user: code-made tanks, desks, pipes, lockers and lights looked worse than the vanilla ones that exist, and most players own the DLCs (a mod using DLC meshes is flagged as needing them) |
