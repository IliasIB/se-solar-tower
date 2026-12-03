---
name: wrap-up
description: End-of-session routine for the Space Engineers modding framework or a mod made from it — keep the KB and MOD.md true, update STATUS and the log, run the checks, commit, list what should go back to the framework, and ask before pushing or syncing. Use when the user says "wrap up", "we're done", or at the end of any session that changed the repo.
---

# Wrap up a session

Run these in order. Do not skip a step silently; if a step does not apply, say so.

1. **Keep the knowledge true first.**
   - Anything general you learned about Space Engineers modding (a limit, a gotcha, a tool quirk, a correction to
     the wiki) must be in the owning `kb/` file, sourced or marked "not verified" (CLAUDE.md rules 5–8). Not only in
     the log, not in `MOD.md`.
   - In a mod copy: anything specific to this mod (IDs, projects, dependencies, overridden vanilla definitions,
     decisions with their date and reason) goes in `MOD.md`.
   - New or changed tools/templates have their row in `tools/README.md` / `templates/README.md`.

2. **`STATUS.md`**
   - `**Last updated:** <today> (<topic>)`: **one line**, never a changelog.
   - Update the state table, *Next*, *Waiting on the user*, *Not verified yet*. Remove what is done.
   - In a mod copy, list under *Upstream* every `kb/`, `tools/` or `templates/` change made this session.

3. **Log entry** in `log/<YYYY-MM>.md` (create the file if the month is new):
   ```
   ## <YYYY-MM-DD>: <topic>

   **Asked:** …
   **Changed:** in the mod/framework … / in the KB …
   **Tested:** what was checked, and what the user tested in game (or "not tested in game")
   **Left:** …
   ```

4. **Checks**
   - `python3 tools/check_links.py`
   - `python3 tools/check_mod.py` (every mod project; add `--schema` if `.sbc` files changed) and
     `python3 tools/check_mod.py --loose --schema templates/sbc` if templates changed
   - `dotnet build` in each MDK2 project, if code, content or packages changed (this also deploys it)
   - `sh tools/test_guard.sh` if the guard hook changed (add a case for the new rule)

   If something fails, fix it or tell the user why it stays failing; never commit over a red check silently.

5. **Commit**
   - `git status` and read the diff: no credentials, no `mdk.local.ini`, no `bin/`/`obj/`, no `tools/.cache/`.
   - Framework paths (`CLAUDE.md`, `kb/`, `tools/`, `templates/`, `.claude/`, `.github/`, `.gitignore`,
     `.gitattributes`) and mod files in **separate commits**, so the framework part can be carried over cleanly.
   - Messages say what changed in the mod and what changed in the KB/tools.

6. **Ask before anything outward-facing**
   - `git push`, only if a remote exists and the user says so.
   - In a mod copy with *Upstream* items: offer `python3 tools/framework_sync.py push` (review), and run
     `push --apply` only if the user agrees; then commit in the framework repo.
   - Publishing is the user's, in game: if the mod is ready, hand over the checklist from `kb/procedures.md`.

7. **Report** to the user in a few lines: what changed, what was verified (and how), what was not (especially
   "not tested in game"), what is still open.
