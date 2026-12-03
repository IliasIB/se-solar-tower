---
name: new-mod
description: Start a new Space Engineers mod in a fresh copy of the se-modding framework — interview the user about the mod, run tools/new_project.py init and add, do the first build and check, and hand over the first in-game test. Use when the user has just copied the framework and wants to start a mod, or says "new mod" / "start a mod".
---

# Start a new mod

Precondition: you are in a **copy** of the framework, not the framework repo itself (`tools/new_project.py init`
refuses to run there). If you are in the framework, tell the user to copy it first:
`cp -r ~/Repositories/se-modding ~/Repositories/<mod-repo>` and open a session there.

1. **Orient.** Read `CLAUDE.md`, `kb/README.md`, and `kb/overview.md` (what is possible, which project kind fits).

2. **Interview** (ask only what you cannot infer; one round if possible):
   - What should the mod do, in a sentence or two? Check it against `kb/overview.md#hard-limits-worth-knowing-up-front`
     and say plainly if part of it is not possible or needs a framework mod.
   - Display name, and a **SubtypeId prefix** (2–12 letters/digits, e.g. initials of the mod).
   - Which parts: SBC, C# (session/block logic), models, textures, sounds, PB script? This decides the projects:
     everything except a PB script lives in one `mod` project; a PB script is its own `pbscript` project.
   - Project folder name(s): no spaces, permanent (it becomes the mod folder and Workshop identity).
   - Steam only, or mod.io too? Any DLC assets? Known dependencies?

3. **Prerequisites.** `python3 tools/se_paths.py` (game found, data folder exists: if not, the user launches the
   game once), `dotnet --list-sdks` (9 or 10; Fedora: `sudo dnf install dotnet-sdk-10.0`, which the user runs),
   `dotnet new list mdk2` (else `dotnet new install Mal.Mdk2.ScriptTemplates`).

4. **Scaffold.**
   - `git init -b main` if the copy has no git history of its own yet (ask if unsure).
   - `python3 tools/new_project.py init --name "<Name>" --prefix <PREFIX>`
   - `python3 tools/new_project.py add mod <Project> [--session]` and/or `add pbscript <Project>`
   - Fill in `MOD.md` from the interview: summary, kinds, platforms, DLC, dependencies, first decisions.

5. **First build.** `dotnet build <Project>` for each project, then `python3 tools/check_mod.py`. A brand-new mod
   with no `.sbc` and no code has an empty `Content/Data`: that is expected until the first content lands, but the
   game needs a `Data/` folder, so add the first definition or the session component before testing in game.

6. **First content.** Follow the matching checklist in `kb/procedures.md` for the first real feature. Copy vanilla
   definitions with `tools/sbc_find.py`; never write them from memory.

7. **Hand over the first in-game test** (`kb/testing.md#the-loop`): exactly what to load and look at. Afterwards read
   `python3 tools/se_log.py --mod <Project>`.

8. **Commit** (framework files untouched by `init` need no commit of their own; the mod files do) and run the
   `wrap-up` skill at the end of the session.
