# {{MOD_NAME}}

<!-- One paragraph for humans: what this mod does. This can become the Workshop description later. -->

A Space Engineers mod, made from the se-modding framework:

- **What it is, IDs, decisions:** [MOD.md](MOD.md)
- **Right now:** [STATUS.md](STATUS.md)
- **How Space Engineers modding works:** [kb/](kb/README.md)
- **Helpers:** [tools/](tools/README.md)

## Build and test

```sh
python3 tools/check_mod.py          # lint the mod content
dotnet build <ProjectFolder>        # compile, check the whitelist, deploy into the game's Mods folder
python3 tools/se_log.py             # after playing: errors from the newest game log
```

Then in game: Load Game → test world → Edit Settings → Mods → add the local mod.

**Agents start at [CLAUDE.md](CLAUDE.md).**
