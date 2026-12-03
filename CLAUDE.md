# se-modding — framework for building Space Engineers mods

This repo is two things at once: the **framework** (knowledge, tools, templates and agent rules for modding Space
Engineers 1 on Linux) and the **template** for a new mod. A mod starts as a copy of this repo; see
[README.md](README.md) for how. Everything you need is here; nothing you need is only in your context.

## Where am I?

- **`MOD.md` exists:** you are in a mod copy. `MOD.md` says what this mod is; the project folder(s) it names hold the
  mod itself.
- **No `MOD.md`:** you are in the framework repo. Work here improves the framework for every future mod.

## Orient yourself first

Before doing anything in a new session:

1. `git pull` if a remote is configured: the repo may be used from more than one PC.
2. Read `STATUS.md`: current state, open tasks, what is not verified. In a mod copy, read `MOD.md` too.
3. Read `kb/README.md` (the question → file index), then **only** the file that owns your topic.
4. Before touching the game install or its data folder, read `kb/environment.md`: on this machine the game runs under
   Proton, so its data folder is inside a Wine prefix, not where Windows-oriented docs say.

Then do the work. At the end of the session, run the `wrap-up` skill (or run it when the user says "wrap up").
To start a new mod in a fresh copy, run the `new-mod` skill.

## Knowledge vs. usable

The user wants this distinction kept sharp:

| Kind | Where | Rule |
|---|---|---|
| **Knowledge**: how Space Engineers modding works, what is possible, which tool does what | `kb/` | Describes how things *are*. Sourced. Shared by every mod. |
| **Usable**: things you run or copy | `tools/`, `templates/`, `.claude/` | Must work. Verified or marked "not verified". |
| **This mod**: what it is, its IDs, its own decisions | `MOD.md`, `README.md`, `STATUS.md`, `log/`, project folders | Exists only in a mod copy. Never put general SE knowledge here. |

Framework-owned paths (synced between copies by `tools/framework_sync.py`): `CLAUDE.md`, `kb/`, `tools/`,
`templates/`, `.claude/`, `.github/`, `.gitignore`, `.gitattributes`. Everything else belongs to the copy.

## Layout

| Path | What it is |
|---|---|
| `CLAUDE.md` | This file: rules and orientation for agents |
| `README.md` | For humans. In the framework: how to start a mod. In a mod copy: the mod's own readme |
| `STATUS.md` | Current state, open tasks, what is not verified. Short |
| `MOD.md` | Mod copies only: what the mod is, its projects, IDs, dependencies, mod-specific decisions |
| `kb/` | The knowledge base. Start at `kb/README.md` |
| `tools/` | Reusable helper scripts, each with a row in `tools/README.md` |
| `templates/` | SBC and C# snippets, and the files `tools/new_project.py` writes into a new copy |
| `<ProjectName>/` | Mod copies only: an MDK2 project (mod or PB script), created by `tools/new_project.py add` |
| `art/` | Mod copies only: source assets that are never deployed (`.blend`, layered images, raw audio) |
| `log/YYYY-MM.md` | Session log: one dated entry per working session |
| `.claude/` | Project settings, the guard hook, the `wrap-up` and `new-mod` skills |

## Rules

1. **Ask before anything outward-facing.** Edit files in this repo freely when the user asks for a change. Publishing
   to the Steam Workshop or mod.io, pushing, opening PRs, and writing into another repo (including
   `tools/framework_sync.py push --apply`) happen **only when the user asks for that action**. Publishing is done by
   the user in-game; you cannot and must not try.
2. **Leave irreversible actions to the user.** Do not delete anything in the game's data folder (saves, `Mods/`,
   `Storage/`, `modinfo.sbmi`) or the game install. Do not run `git push --force`, `git reset --hard` or
   `git clean -f`. Show the exact command and let the user run it (`! <command>` in the prompt).
   One exception: throwaway test mods you made, named `ZZTest*` in `Mods/` ([kb/testing.md](kb/testing.md#the-loop)),
   you remove yourself when the test is done.
   `.claude/hooks/guard.sh` enforces this; it is a seatbelt, not permission to try.
3. **Never edit game files.** `Content/` in the game install is read-only reference. To change a vanilla definition,
   copy it into the mod (`tools/sbc_find.py` extracts one) and edit the copy.
4. **Base new definitions on vanilla.** Start every new definition from a vanilla one of the same type
   (`tools/sbc_find.py`), so no required element is missing. Do not write SBC from memory.
5. **The KB describes how things ARE.** No "since…", no "was X, now Y", no finished investigations: that is `log/`.
   Dates only in `kb/decisions.md`, in `MOD.md`'s decision table, and on facts that go stale ("checked on game build
   26815036"). **No dates in headings**: headings become link anchors that break.
6. **Source every KB fact.** Link the wiki page, API doc or file it came from, or say "verified here" with how.
   Mark anything else "not verified" and list it in `STATUS.md`. When the KB and the wiki disagree, check the game
   (decompile, test) before changing either.
7. **One owner per fact.** Each fact lives in exactly one file; the rest link to it. If you find it twice, delete one.
8. **Keep the KB true, in the same session.** When you learn something general about modding (a limit, a gotcha, a
   tool quirk), write it into the owning `kb/` file, not only into the log or `MOD.md`. In a mod copy, list it under
   *Upstream* in `STATUS.md` so it reaches the framework.
9. **Verify, do not trust.** A change is done when the checks pass (`python3 tools/check_mod.py`, `dotnet build` for
   each project) and, for anything the game must load, when it has been tested in-game. You cannot run the game: say
   exactly what the user should test, then read the log with `tools/se_log.py`. Say what you did not verify.
10. **Never write secrets into the repo.** There are few in modding, but Steam credentials, API keys and personal
    paths outside `$HOME` conventions stay out. Workshop IDs are public and are fine.
11. **Licences.** The game's own assets may be used in mods (DLC assets need the DLC flag, see `kb/publishing.md`).
    Other people's mods and code need permission. Do not paste code from CC BY-NC-SA sources (e.g. THDigi's
    examples) into templates; link to them.
12. **Reusable helpers go in `tools/`** with a row in `tools/README.md`. Python 3 standard library only. One-off
    scripts and scratch files stay in the session scratchpad.
13. **Split a KB file** into a folder with a short hub file once it passes ~250 lines. Agents read whole files.
14. **Ask when something is ambiguous** instead of guessing. If you must record a guess, mark it "not verified".

## Git

- `git pull` at the start of a session if there is a remote.
- Keep framework changes (`kb/`, `tools/`, `templates/`, `.claude/`, …) and mod changes in **separate commits**, so
  the framework part can be carried over cleanly.
- Never `git add -f` and never `git push --force`. Push only when the user asks.
- Before committing, check `git status` and the diff for anything secret-looking.

## End of session

Run the `wrap-up` skill. In short: KB and `MOD.md` true, `STATUS.md` and the log updated, checks pass, commit, and
ask before pushing or syncing to the framework.
