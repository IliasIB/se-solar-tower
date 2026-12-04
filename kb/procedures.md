# Procedures

Checklists. They exist because the forgettable tail of a change (category, blueprint entry, localization, the
in-game check) is what breaks later. Each step links the KB file that explains it.

## Start a new mod

1. Copy the framework: `cp -r ~/Repositories/se-modding ~/Repositories/<mod-repo>` (or `git clone`), then
   `cd` into it and run the `new-mod` skill, or by hand:
2. `python3 tools/new_project.py init --name "<Mod Name>" --prefix <Prefix>` writes `MOD.md`, `README.md`,
   `STATUS.md` and a fresh `log/`, and records which framework commit the copy came from.
3. `python3 tools/new_project.py add mod <ProjectName>` and/or `add pbscript <ProjectName>`. The project name
   becomes the mod's folder name: no spaces, stable forever.
4. `dotnet build` in each project; `python3 tools/check_mod.py`; one in-game load to see it in the mod list.
5. Commit. Fill in `MOD.md` as decisions are made.

## Add a block that reuses a vanilla model or behaviour

1. Pick the vanilla block closest in **type** and look: `python3 tools/sbc_find.py --text DisplayName_… ` or
   `--subtype …` ([sbc.md](sbc.md#start-from-vanilla)).
2. Copy that definition into `Content/Data/CubeBlocks_<Prefix>.sbc` (`sbc_find.py --subtype X --wrap > file` prints a
   complete file). Change `SubtypeId` to `<Prefix>_<LG|SG>_<Name>`, then `DisplayName`, `Description`, components,
   `PCU`, stats.
3. Keep the vanilla `<Model>`/`<Icon>` paths (they fall back to game content) or point them at your assets.
4. Add it to the assembler: `templates/sbc/BlueprintClassEntries.sbc` with `BlueprintSubtypeId="<TypeId>/<SubtypeId>"`.
5. Add it to G-menu categories: `templates/sbc/BlockCategories.sbc`, at least the large/small grid category. Copy
   `Name` values from the vanilla `BlockCategories.sbc`.
6. Optional: a scroll group (`templates/sbc/BlockVariantGroups.sbc`), progression (`ResearchBlocks`), localization
   ([mod-structure.md](mod-structure.md#localization)).
7. DLC model or texture? Add `<DLC>` ([publishing.md](publishing.md#dlc-content)).
8. `python3 tools/check_mod.py`, `dotnet build`; in game: G-menu (both categories, search by subtype), assembler
   Blocks tab, placing, colouring, grinding.

## Add a block with a custom model

1. Model in Blender + SEUT ([model-pipeline.md](model-pipeline.md)), or on Linux with `tools/mwm_build.py`
   ([Build a model on Linux](#build-a-model-on-linux)); `.blend` in `art/`. SubtypeId as above.
2. Export into the project's `Content/` (`Models/…`, icon under `Textures/`, starter `Data/CubeBlocks/<SubtypeId>.sbc`;
   `mwm_build.py --sbc … --like …` writes one).
3. Complete the starter definition from the closest vanilla one: components, `CriticalComponent`,
   `BuildTimeSeconds`, `DisassembleRatio`, `PCU`. New armor shapes are plain `CubeBlock`s without the armor
   elements ([overview.md](overview.md#hard-limits-worth-knowing-up-front)).
4. Steps 4–8 of the previous checklist.
5. In game, also: mountpoints (F11 → Mount points), mirroring, build stages, collisions (F11 → Physics
   primitives), LODs via Model Quality. Model changes need a full game restart ([testing.md](testing.md)).

## Build a model on Linux

The Wine route of [model-pipeline.md](model-pipeline.md#route-b-wine-on-linux-experimental), wrapped in
`tools/mwm_build.py` (verified here in game: a 2.5 m cube, an off-centre L-shape, rotated and parented colliders, and
a block with a LOD, three build stages and a subpart, a cargo block with interaction areas, conveyor ports and a
highlight).

1. Once per PC: the Wine prefix with Wine Mono and Havok Content Tools 2013
   ([model-pipeline/collision.md](model-pipeline/collision.md)), a native Blender, the Mod SDK. Check with
   `python3 tools/mwm_build.py --check`.
2. In Blender (`.blend` in `art/`, 1 unit = 1 m): visual meshes with materials named after vanilla SE materials;
   collision as separate meshes with a rigid body (Physics tab: shape Box/Convex Hull/…, at most 10); they may be
   moved, rotated, scaled or parented freely. For LODs and build stages put each model in a top-level collection
   `Main`, `LOD1` (custom property `lod_distance`), `BS1`, `BS1 LOD1`, …; a subpart is an empty `subpart_<X>` with a
   text custom property `file` = the subpart's model name, and the subpart is built from its own `.blend` with
   `--subpart` into the same folder. Interaction areas and conveyor ports are empties named `detector_…`, scaled to
   the box size ([assets.md](assets.md#dummies-the-game-reads)); for a `highlight`, parent everything to one root
   mesh and the `<x>_section` meshes directly to it. A material with a non-vanilla name is a custom material: give it Image Texture
   nodes with `_cm`/`_ng`/`_add`/`_alphamask` images (sources in `art/`) and pass `--textures
   <Project>/Content/Textures/Models/<…>`; the tool converts them with texconv (the tool's docstring has the
   details). Mountpoints: flat meshes (planes) on the block's outer faces in a top-level `MountPoints`
   collection ([sbc.md](sbc.md#mountpoints)), and optionally the whole set for build stage n in `MountPoints BS<n>`
   (a stage without one keeps the previous stage's); the tool prints `<Size>`, `<MirroringX/Y/Z>` ([sbc.md](sbc.md#mirroring))
   and `<MountPoints>`.
3. `python3 tools/mwm_build.py art/<X>.blend --name <SubtypeId> --out <Project>/Content/Models/<…> --icon
   <Project>/Content/Textures/GUI/Icons/<SubtypeId>.dds` (`--icon-only` to iterate on the icon). On failure
   it keeps the work folder with every step's log. `python3 tools/mwm_info.py <out>/<SubtypeId>.mwm` shows what
   arrived: materials, sections, dummies with their box sizes, LODs.
   For a new block add `--sbc <Project>/Content/Data/CubeBlocks/<SubtypeId>.sbc --like <vanilla SubtypeId>` (a
   vanilla block of the same type, [sbc.md](sbc.md#start-from-vanilla)): it writes a starter definition, that block
   with `SubtypeId`, `DisplayName`, `Model`, `Icon`, `CubeSize`, `Size`, `ModelOffset`, `MountPoints`,
   `BuildProgressModels`, `BlockPairName` and `Mirroring…` set from the model, and the vanilla model's own elements
   (armor `Skeleton`/`CubeDefinition`, `Center`, `DLC`, `MirroringBlock`, …) removed; it lists what is left to check.
   It never overwrites the file.
4. On a rebuild, paste what the tool prints (`<Icon>`, `<BuildProgressModels>`, `<Size>`, `<Mirroring…>`,
   `<MountPoints>`) into the definition. Finish it: steps 3–5 of
   [Add a block with a custom model](#add-a-block-with-a-custom-model).

## Base a model on a vanilla one

Verified here: the industrial refinery without its stairs, as a new assembler block, loaded and worked in game.

1. `python3 tools/mwm_import.py --block <vanilla SubtypeId> --lods --out art/<X>.blend` (or a `.mwm` path). The
   Mod SDK's `OriginalContent/Models` also has most vanilla sources as `.fbx`/`.hkt` ([assets.md](assets.md#models-mwm)).
2. Edit every model the change concerns: Main, each LOD and each build stage. Vanilla meshes are many loose parts,
   so selecting the loose parts inside a box removes a feature cleanly in all of them; render the result to check.
3. Delete faces whose material the tool reports as missing from the Mod SDK library (vanilla has a few hidden
   ones), or rename them to a library material.
4. Add collision: rigid-body meshes in `Main` (at most 10), [model-pipeline/collision.md](model-pipeline/collision.md).
5. Build as in [Build a model on Linux](#build-a-model-on-linux). Keep the vanilla block's mountpoints if the outer
   faces did not change, and flag the definition with the vanilla model's `<DLC>`
   ([publishing.md](publishing.md#dlc-content)).

## Rebalance a vanilla definition

1. `sbc_find.py` to get the current definition. Copy it **whole**: overrides replace the entire definition
   ([sbc.md](sbc.md#override-behaviour)).
2. Keep `TypeId` and `SubtypeId` unchanged; edit values only. Record the reason in `MOD.md`.
3. After a game update, re-diff your copy against the new vanilla one: `sbc_find.py --diff <your.sbc>`.

## Add an item and its recipe

1. Item from the closest vanilla item (`Components.sbc`, `PhysicalItems.sbc`, `AmmoMagazines.sbc`), new subtype.
2. Blueprint from a vanilla `Blueprints.sbc` entry, unique subtype; `Prerequisites`/`Results` reference item IDs
   ([sbc.md](sbc.md#how-definitions-link)).
3. `BlueprintClassEntries` into the right class: look up the production block's `<BlueprintClasses>`.
4. Icon (`.dds`/`.png`), model or a vanilla one. Check in game: assembler tab, crafting, inventory.

## Add C# behaviour to a block

1. Read [mod-scripting.md](mod-scripting.md#entry-points). Copy `templates/cs/BlockLogic.cs` into the project, set
   the namespace, class name, object builder type (`MyObjectBuilder_<TypeId>`) and subtype(s).
2. Need saved settings? `MyModStorageComponent` + `templates/sbc/ModStorageGuid.sbc` with a fresh GUID
   ([mod-scripting.md](mod-scripting.md#saving-and-syncing-data)).
3. Multiplayer: decide who is authoritative; sync with `MySync` or packets.
4. `dotnet build` (analyzer must be clean); in game: F11 error list, then `tools/se_log.py --mod <Name>`.

## Add a session component

Copy `templates/cs/Session.cs`, set the namespace and class name, keep only the update methods you use (and their
`MyUpdateOrder` flags). Unhook everything in `UnloadData()`.

## Add a sound

`.wav` 44.1 kHz 16-bit **mono** for 3D sounds under `Content/Audio/`; an `Audio` definition from
`templates/sbc/Audio.sbc`; reference the audio subtype where needed ([assets.md](assets.md#sounds)). For the
Sound Block's list, also add it to a `SoundCategory` from `templates/sbc/SoundCategories.sbc`.

## Publish or update

The user publishes; prepare and hand over this list ([publishing.md](publishing.md)):

1. `check_mod.py` clean (thumbnail size, no leftovers), `dotnet build` done, tested in game, multiplayer tested if
   scripted.
2. Thumbnail present and in limits; DLC flags set; dependencies listed in `MOD.md` and the description.
3. Workshop description and change notes drafted (from `MOD.md` and the log).
4. User publishes in game. Then: copy the new `modinfo.sbmi` from the deployed folder into `Content/`, record the
   IDs in `MOD.md`, commit.

## Carry framework changes between a mod and the framework

Framework-owned paths: `CLAUDE.md`, `kb/`, `tools/`, `templates/`, `.claude/`, `.github/`, `.gitignore`,
`.gitattributes`.

- **See what differs:** `python3 tools/framework_sync.py status` (framework at `../se-modding` by default, or
  `--framework <path>`).
- **Bring framework updates into the mod:** `framework_sync.py pull`, review the listed files, then
  `pull --apply`. Commit separately from mod work.
- **Send KB/tool improvements back:** only when the user asks. `framework_sync.py push` to review, then
  `push --apply`, then commit **in the framework repo** with a message naming the mod it came from. Only general
  knowledge goes back, never mod-specific facts.

## Something is broken: first look

| Symptom | Look at |
|---|---|
| Mod not in the mod list | Deployed folder exists in `<data>/Mods/`? `mdk.local.ini` output path ([environment.md](environment.md)) |
| `LOADED ONLY n/6 PHASES` | Missing `Data/` folder ([mod-structure.md](mod-structure.md)) |
| Block missing from G-menu | `BlockCategories` `Name` matches vanilla? Subtype spelled the same everywhere? |
| Not in the assembler | `BlueprintClassEntries` class name and `TypeId/SubtypeId` |
| Pink or missing textures | Texture path, BC7 format, `.mwm` under `Models/` ([assets.md](assets.md)) |
| Script did nothing | F11 compile errors; descriptor type is the entity OB, not a definition; ghost-grid check; update flags |
| Change not visible | Needs a restart? ([testing.md](testing.md#what-needs-what-to-apply)) |
| Crash | `tools/se_log.py`, then the [Known solutions](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Known_Solutions_to_crashes_or_errors) page |

Read-only first: establish what is wrong before changing anything.
