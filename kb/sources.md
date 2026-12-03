# Sources

Where the knowledge in `kb/` comes from, and where to look for more. Prefer these over memory or forum posts.

## Primary

| Source | What | Notes |
|---|---|---|
| [spaceengineers.wiki.gg: Modding](https://spaceengineers.wiki.gg/wiki/Modding) | Tutorials, references (every SBC definition, block types, whitelist), tools, troubleshooting | Keen-endorsed, community-maintained. Read via its MediaWiki API: `https://spaceengineers.wiki.gg/api.php?action=parse&page=<Title>&prop=wikitext&format=json` |
| [spaceengineers.wiki.gg: Scripting](https://spaceengineers.wiki.gg/wiki/Scripting) | Programmable block scripting guides | Much of it adapted from Malware's MDK wiki |
| The game's `Content/Data/*.sbc` | Ground truth for current vanilla definitions | `tools/sbc_find.py` |
| The game's `Bin64/*.dll` | Ground truth for API behaviour | Decompile with `ilspycmd` ([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Programming/Exploring_the_game_code)) |
| [Official ModAPI docs](https://keensoftwarehouse.github.io/SpaceEngineersModAPI/api/index.html) | Mod API reference | Incomplete |
| [Community ModAPI docs](https://malforge.github.io/spaceengineers/modapi/) | Mod API reference | Should be complete; no .NET whitelist |
| [MDK2 docs](https://malforge.github.io/spaceengineers/mdk2/), [MDK2 source](https://github.com/malforge/mdk2) | Build tooling for mods and PB scripts | Source shows exact packing behaviour (`Source/Mdk.CommandLine/Mod/Pack/`) |
| [Keen modding guides](https://www.spaceengineersgame.com/modding-guides/modding/) | Official basics, model viewer, advanced 3D, collision models, weather, encounters | |

## Examples and schemas

| Source | What | Licence |
|---|---|---|
| [THDigi/SE-ModScript-Examples](https://github.com/THDigi/SE-ModScript-Examples) | Mod script examples: session/game logic, terminal controls, networking, TSS, many more | CC BY-NC-SA 4.0: read and link, do not copy into templates |
| [Equinox-/unofficial-keen-schemas](https://github.com/Equinox-/unofficial-keen-schemas) | XSD for `.sbc`: [space-vanilla.xsd](https://storage.googleapis.com/unofficial-keen-schemas/latest/space-vanilla.xsd) (XSD 1.0) | see repo |
| [enenra/space-engineers-utilities](https://github.com/enenra/space-engineers-utilities) | SEUT source and issues | see repo |
| Mod SDK `OriginalContent` | Vanilla model sources (`.fbx`/`.hkt`/`.xml`), DLC included | DLC rules in its `Models/Readme.txt` ([publishing.md](publishing.md#dlc-content)) |

## Change tracking

- [Modding-relevant changes per game patch](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Overview_of_Modding-Relevant_Changes_in_Game_Patches)
  (pages per version 1.200–1.211). Check it after a game update, then re-diff overridden vanilla definitions
  ([procedures.md](procedures.md#rebalance-a-vanilla-definition)).

## People and places

Keen's Discord (`#modding-programming`, `#modding-art-sbc`) for questions the sources do not answer; the SEUT
Discord for SEUT. Mods' Workshop pages for mod-specific bugs.
