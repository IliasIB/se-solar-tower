# templates

Starting points to copy. Placeholders: `PREFIX` = the mod's SubtypeId prefix without the underscore (from
`MOD.md`), `ModNamespace` = the project's namespace (usually the project name). After copying, replace every
placeholder and run `python3 tools/check_mod.py`.

These are deliberately small. A full definition (a block, an item) is **not** templated: copy the closest vanilla
one with `tools/sbc_find.py --wrap` instead, so it matches the current game ([kb/sbc.md](../kb/sbc.md#start-from-vanilla)).

| File | For | Notes |
|---|---|---|
| `sbc/BlueprintClassEntries.sbc` | Putting blocks/blueprints in production tabs | Additive |
| `sbc/BlockCategories.sbc` | G-menu categories | Additive, keyed by `Name` |
| `sbc/BlockVariantGroups.sbc` | A scroll group | A new subtype makes a new group |
| `sbc/Blueprint.sbc` | A recipe for an item | Blocks need none |
| `sbc/Audio.sbc` | A sound definition | Mono for 3D |
| `sbc/SoundCategories.sbc` | Sounds in the Sound Block's list | A new subtype makes a new category |
| `sbc/ModStorageGuid.sbc` | Claiming a `MyModStorageComponent` GUID | Fresh GUID per mod |
| `cs/Session.cs` | A session component (world-wide logic) | `new_project.py add mod X --session` copies it |
| `cs/BlockLogic.cs` | A game logic component on a block type | Set the object builder type and subtypes |
| `copy/MOD.md`, `copy/README.md`, `copy/STATUS.md` | Files `new_project.py init` writes into a new mod copy | `{{…}}` placeholders are filled by the tool |

The SBC snippets pass `check_mod.py --loose --schema` (CI checks this). The C# templates are compiled when a
project is created and built; see `STATUS.md` for whether that has been verified.
