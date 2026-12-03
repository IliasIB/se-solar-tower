# se-modding

A reusable framework for building **Space Engineers 1** mods on Linux, with Claude Code as the working partner:
a knowledge base of how SE modding works, tools that check and scaffold mods, templates, and agent rules. It is also
the template: every new mod starts as a copy of this repo.

- **Right now:** [STATUS.md](STATUS.md)
- **How SE modding works:** [kb/](kb/README.md), starting at the question → file index
- **Helpers:** [tools/](tools/README.md) · **Snippets:** [templates/](templates/README.md)
- **Why it is built this way:** [kb/decisions.md](kb/decisions.md)

**Agents start at [CLAUDE.md](CLAUDE.md).**

## Start a new mod

```sh
cp -r ~/Repositories/se-modding ~/Repositories/my-mod     # or: git clone ~/Repositories/se-modding ~/Repositories/my-mod
cd ~/Repositories/my-mod
claude                                                      # then: "start a new mod" (runs the new-mod skill)
```

Or by hand:

```sh
python3 tools/new_project.py init --name "My Mod" --prefix MYM   # MOD.md, README.md, STATUS.md, fresh log
python3 tools/new_project.py add mod MyMod --session             # SBC/C#/models/textures/audio, one project
python3 tools/new_project.py add pbscript MyScript               # a programmable block script, if any
dotnet build MyMod                                               # compile, check whitelist, deploy into the game
python3 tools/check_mod.py                                       # lint the content
```

One-time setup on a new machine: Steam with Space Engineers (launched once, so its data folder exists), the .NET SDK
(`sudo dnf install dotnet-sdk-10.0`), and the MDK2 templates (`dotnet new install Mal.Mdk2.ScriptTemplates`).
`python3 tools/se_paths.py` shows what was found. See [kb/environment.md](kb/environment.md).

## Keep mods and the framework in step

Knowledge learned while making a mod belongs to every future mod. In a mod copy, `python3 tools/framework_sync.py
status` shows how its framework files (`CLAUDE.md`, `kb/`, `tools/`, `templates/`, `.claude/`, …) differ from this
repo; `pull` brings framework updates in, and `push` carries improvements back.

## What is where

| Knowledge (read) | Usable (run or copy) | Per mod (only in a copy) |
|---|---|---|
| `kb/` | `tools/`, `templates/`, `.claude/` | `MOD.md`, `README.md`, `STATUS.md`, `log/`, `<Project>/`, `art/` |
