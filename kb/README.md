# Knowledge base index

How Space Engineers 1 modding **is**, and why this framework does it the way it does. Find your question, read
that one file.

| Question | File |
|---|---|
| What kinds of mods exist? What can and cannot be modded? Which kind do I need for my idea? | [overview.md](overview.md) |
| Where is the game, where does it read mods from, what runs on Linux on this machine? | [environment.md](environment.md) |
| Which tools exist, which does this framework use, and which work on Linux? | [tools.md](tools.md) |
| What does a mod folder look like? How are mods loaded and in what order? | [mod-structure.md](mod-structure.md) |
| How do `.sbc` definitions work: overriding, adding, linking, pitfalls? | [sbc.md](sbc.md) |
| How do C# mod scripts work: entry points, whitelist, saving, multiplayer sync? | [mod-scripting.md](mod-scripting.md) |
| How do programmable block (ingame) scripts work, and their limits? | [pb-scripting.md](pb-scripting.md) |
| Models, textures, sounds: formats and how they are referenced | [assets.md](assets.md) |
| How do I get a 3D model from Blender into the game (and the Linux problem)? | [model-pipeline.md](model-pipeline.md) |
| What makes a block model look like vanilla (detail, decals, triangle budget)? | [model-pipeline/detailing.md](model-pipeline/detailing.md) |
| How do I test a mod, what needs a restart, where are the logs, what does this error mean? | [testing.md](testing.md) |
| How do I publish or update a mod? Thumbnail rules, DLC rules, mod policy | [publishing.md](publishing.md) |
| Step-by-step checklists: add a block, a script, a model; publish; carry KB changes to the framework | [procedures.md](procedures.md) |
| Why is the framework built this way? Can I change it? | [decisions.md](decisions.md) |
| Where does this knowledge come from? Docs, API references, examples, schemas | [sources.md](sources.md) |

## Conventions

- **Current state only.** No history, no "was X": that is `../log/`.
- **Sourced.** Each fact links where it came from, or says "verified here" and how. Otherwise it says
  "not verified" and is listed in `../STATUS.md`.
- **Dates** only in [decisions.md](decisions.md) and on facts that go stale ("checked on game build 26815036").
  Never in headings.
- **One owner per fact.** Everything else links to it. Relative links; `tools/check_links.py` verifies them.
- **General knowledge only.** Facts about one particular mod belong in that copy's `MOD.md`.
- **Split** a file into a folder with a short hub file once it passes ~250 lines.
- **The wiki is the main source** (spaceengineers.wiki.gg, Keen-endorsed and community-maintained). Summarise and
  link; do not copy whole pages. Its text is licensed separately from this repo.
