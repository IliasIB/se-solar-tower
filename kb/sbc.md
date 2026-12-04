# SBC definitions

`.sbc` files are XML that define nearly all of the game's content. Main source:
[wiki: SBC things to know](https://spaceengineers.wiki.gg/wiki/Modding/Reference/SBC). Per-definition element docs
are on the wiki's [Modding Reference](https://spaceengineers.wiki.gg/wiki/Modding/Reference#SBC_Modding_Reference),
and the same docs show in your editor through the XSD schema ([tools.md](tools.md#sbc-and-content)).

## File rules

- The extension must be **lower-case `.sbc`**. `.SBC` or `.Sbc` is silently ignored.
- Every `.sbc` under the mod's `Data/` is loaded, recursively. File names and folders are free.
- Root element `<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">`,
  then **list elements** (`<CubeBlocks>`, `<PhysicalItems>`, `<Blueprints>`, …) holding the definitions.
- **Do not open the same list element twice in one file**: the second replaces the first
  (warning in the wiki's example). `tools/check_mod.py` checks this.
- Attributes and elements are not interchangeable, and case matters. Some vectors are attributes (`<X x=".." />`,
  `SerializableVector3`), others child elements (`Vector3`); copy the form vanilla uses.
- Files with a `B5` suffix (`.sbcB5`, `.sbsB5`) are binary caches the game generates for prefabs, saves and
  blueprints. After editing such an `.sbc`, delete its cache or the game keeps reading the old one.
- Never edit the game's own files. Copy the definition into the mod and edit the copy
  ([wiki: Creating and Uploading Mods](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Creating_And_Uploading_Mods)).

## Identity: TypeId and SubtypeId

A **definition** is one XML element with an `<Id>` (or `Type`/`Subtype` attributes). Its full ID is
**TypeId + SubtypeId**:

- **Same full ID as an existing definition → override** of that definition.
- **New full ID → new definition.** `SubtypeId` can be invented; **`TypeId` cannot**.
- `SubtypeId` alone is not unique: vanilla has five blocks with an empty subtype, each of a different type. Do not
  use empty subtypes in mods.
- Give every subtype a **mod prefix** (`<Prefix>_LG_…`), so log errors point at your mod and IDs cannot clash
  ([wiki: Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block)).
  The prefix for a mod is recorded in its `MOD.md`.

### TypeId vs xsi:type

`<Definition xsi:type="MyObjectBuilder_LightingBlockDefinition">` only tells the deserializer which class holds the
XML. `<TypeId>InteriorLight</TypeId>` decides what the object *is* in game. There is no naming rule linking the two;
the [CubeBlocks table](https://spaceengineers.wiki.gg/wiki/Modding/Reference/SBC/CubeBlocks) lists each block type
with its `xsi:type`. **Never put an `xsi:type` value where an ID is asked for.**

When one definition references another, some fields want only a subtype, some a full ID, and some accept the
`MyObjectBuilder_` prefix on the type (`MyObjectBuilder_LargeGatlingTurret` = `LargeGatlingTurret`). Blocks get
automatic blueprints named `<TypeId>/<SubtypeId>` (`(null)` for an empty subtype).

## Start from vanilla

Never write a definition from memory. Copy a vanilla definition **of the same type** and change the subtype and
values, so no required element is missing and you get current element names
([wiki: Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block)).

```sh
python3 tools/sbc_find.py --subtype LargeBlockSmallGenerator   # print one definition with its source file
python3 tools/sbc_find.py --type Thrust --list                 # list every Thrust subtype
```

To find a definition from its in-game name: look the name up in `Content/Data/Localization/MyTexts.resx`, take the
key (`DisplayName_…`), and search the `.sbc` files for that key
([wiki: Finding SBC](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/SBC/Finding_SBC));
`sbc_find.py --text DisplayName_…` does the search.

## Override behaviour

Definitions are **fully replaced** by an override: an element you leave out falls back to the default in the game
**code**, not to the vanilla `.sbc` value. The defaults on wiki pages are those code defaults. Exceptions
([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Reference/SBC#Definitions_that_get_overwritten_vs_additive_vs_merged)):

| Behaviour | Definitions |
|---|---|
| **Merged** (only the elements you give change) | Environment |
| **Additive** (entries append to existing ones) | BlockCategories, BlueprintClassEntries, MaterialProperties, AnimationController |
| **No override** (vanilla cannot be changed) | Decal, EmissiveColor, EmissiveColorStatePreset |
| **Full override** | everything else |

To change a few values in somebody else's definitions without copying them whole, the options are the
ModAdjusterV2 framework mod or a C# script that edits the definition at load time
([wiki: Modifying Mods by Other Creators](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Modifying_Mods_by_Other_Creators)).

### Not moddable

([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Reference/SBC#Definitions_that_are_not_designed_to_be_modded))

- `AssetModifiers.sbc`, `ArmorModifiers.sbc`, `RadialMenu.sbc`: see their wiki pages.
- `ControllerSchemes.sbc`, `MainMenuInventoryScenes.sbc` (mods load only with a world), `WheelModels.sbc`
  (code disabled), `Game/DLCs.sbc`.
- `Screens/*.gsc`: read only from the game folder. `Scenarios.sbx` only from the game folder, with a workaround on
  its wiki page. `Tutorials.sbx` is unused.

## How definitions link

([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Reference/SBC#How_are_some_definitions_linked))

| Goal | Chain |
|---|---|
| A buildable block | `CubeBlocks` definition (components, model, icon) → `BlueprintClassEntries` (assembler tab) → `BlockCategories` (G-menu) → optional `BlockVariantGroups` (scroll group) → optional `ResearchBlocks` (progression) |
| A craftable item | Item definition (`Components`, `PhysicalItems`, …) → `Blueprints` (recipe) → `BlueprintClassEntries` |
| A weapon | `CubeBlocks` → `Weapons` → `AmmoMagazines` → `Ammos` |
| Inventory and other components | `EntityContainers` links an entity to components; `EntityComponents` defines them |
| Impact effects | `PhysicalMaterial` subtype → `PhysicalMaterials.sbc` → `MaterialProperties.sbc` |
| Random loot | `ContainerTypes` + `<ContainerType>` on the container block in a prefab |

Details that bite:

- **BlockCategories ignore `SubtypeId`**; `<Name>` is the identifier, and `ItemIds` append. Use the exact `Name`
  from the current vanilla `BlockCategories.sbc` (e.g. `Section1_Position1_LargeBlocks`); older tutorials show
  names like `LargeBlocks` that no longer match. Checked on game build 26815036.
- **BlueprintClassEntries live in `BlueprintClasses.sbc`** (bottom). An entry `<Entry Class="LargeBlocks"
  BlueprintSubtypeId="CubeBlock/MyPrefix_LG_Thing" />` adds a block or blueprint to a class without touching any
  production block. To remove one, open the tag and add `<Enabled>false</Enabled>`. Adding a new *class* to an
  existing block needs a full block override or a script
  ([wiki: BlueprintClasses](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/SBC/BlueprintClasses)).
- **Progression (research)** has two files. `ResearchGroups.sbc` defines numbered groups of blocks
  (`<ResearchGroup>` with `<Id Type="MyObjectBuilder_ResearchGroupDefinition" Subtype="27" />` and `<Members>` of
  `<BlockId Type=… Subtype=… />`). `ResearchBlocks.sbc` says which groups unlock a block (`<ResearchBlock>` with the
  block's `<Id>` and `<UnlockedByGroups><GroupSubtype>27</GroupSubtype></UnlockedByGroups>`). To gate a mod block
  behind vanilla blocks, point it at an existing vanilla group: group 27 holds every solar panel and wind turbine,
  DLC variants included (read from the game's `Content/Data`, game build 26815036). A mod's `ResearchBlocks`
  entries add to vanilla's (vanilla blocks stayed locked as usual), and building any one member of a group unlocks
  the block: a mod block in group 27 unlocked when a wind turbine was built (verified here in survival).
- **Blueprint item references** use the item's `<Id>` TypeId/SubtypeId; hand-item definitions are not physical items.
- **DLC assets** in a definition need `<DLC>Name</DLC>` (more than one allowed) ([publishing.md](publishing.md#dlc-content)).

## Mountpoints

A block's `<MountPoints>` lists rectangles, one `<MountPoint>` each, on its outer faces; two blocks attach when a
mountpoint on each overlaps on the shared face. What every attribute does (`Default`, `Enabled`, the
airtightness flags, `PropertiesMask`/`ExclusionMask`, `CouplingTag`) is on
[wiki: MountPoints](https://spaceengineers.wiki.gg/wiki/Modding/Reference/SBC/MountPoints). Check them in game
with F11 → Debug draw → Mount points ([testing.md](testing.md#in-game-diagnostics)).

**Coordinates.** `StartX`/`StartY` and `EndX`/`EndY` are opposite corners in cells, from 0 up to the number of
cells the face has in that direction. The wiki does not say which way each axis runs; the game's
`MyCubeBlockDefinition.TransformMountPointPosition` (decompiled `Sandbox.Game.dll`, game build 26815036) gives:

| Side | Block face | Face in Blender (`mwm_build.py`) | X runs toward | Y runs toward | (0, 0) is the corner |
|---|---|---|---|---|---|
| Front | −Z | −Y | Left | Up | bottom right |
| Back | +Z | +Y | Right | Up | bottom left |
| Left | −X | +X | Back | Up | bottom front |
| Right | +X | −X | Front | Up | bottom back |
| Top | +Y | +Z | Right | Front | left back |
| Bottom | −Y | −Z | Right | Back | left front |

Directions are the block's own (Left = −X, Front = −Z). Verified here by
round-tripping all 9229 vanilla mountpoints through this transform and `tools/mwm_build.py`'s inverse, and in
game: a 1×1×2 block with mountpoints on the whole Back, the front cell of Top and the lower rear quarter of Left
showed them in F11 debug draw where its markers were, attached only there, and auto-rotated by `Default`.

- **No `<MountPoints>`**: every face is fully mountable (decompiled `InitMountPoints`). An empty `<MountPoints />`
  in a mod logs the definition warning `Obsolete default definition of mount points` and is treated the same, so
  it cannot switch mounting off; the wiki's workaround is one disabled zero-size mountpoint.
- The game shrinks each rectangle by 0.001 cells on every side (`SetMountPoints`), so edges that only touch do
  not overlap.
- **Build stages** can change mountpoints: a `<MountPointOverrides>` list of `<MountPoint>`s inside a
  `<BuildProgressModels>` `<Model>` replaces all mountpoints of each side it names; stage 1 starts from
  `<MountPoints>`, each later stage from the previous stage's set (decompiled `InitMountPoints`; the wiki calls it
  unofficial; vanilla uses none). A side is emptied with one `Enabled="false"` mountpoint: disabled ones are
  skipped on both blocks when attaching (`MyCubeGrid`). The game checks the set of the stage a block is at: a newly
  placed block at its starting integrity, a neighbour at its current build level (`MyCubeGrid.CheckConnectivity`,
  `MyCubeBlockDefinition.GetBuildProgressModelMountPoints`); in creative, blocks are placed fully built. Verified
  here in survival: a 1×1×2 block whose frame and middle stage had only Bottom (the other sides emptied that way)
  attached only by its bottom while unfinished, and on its marked faces once welded.
- `tools/mwm_build.py` writes the `<MountPoints>` (and `<Size>`) from rectangles in a `MountPoints` collection,
  and the overrides from `MountPoints BS<n>` collections ([procedures.md](procedures.md#build-a-model-on-linux)).

### Airtightness

How a block seals for pressurization (decompiled `Sandbox.Game.dll`, `MyGridGasSystem.IsAirtightBlock` and
`MyCubeBlockDefinition.InitPressurization`, game build 26815036; not tested in game):

- `<IsAirTight>true</IsAirTight>`: every outer face of every cell seals. `false`: none does.
- **No `<IsAirTight>`**: each cell face on the block's outside seals when one single mountpoint covers that whole
  face (to within 0.05 cells) and has `PressurizedWhenOpen` (default **true**, whatever the wiki's XML default
  suggests). With `PressurizedWhenOpen="false" PressurizedWhenClosed="true"`, it seals only while the block is a
  closed door. Two mountpoints that together cover a face do not seal it.
- A block with `<BuildProgressModels>` seals not at all until it is built past the last stage's
  `BuildPercentUpperBound`.

`<Center>` is the cell the block's position refers to; without it the game uses `(Size - 1) / 2`, rounded down
(`MyCubeBlockDefinition.Init`).

## Mirroring

With symmetry mode on, the game places a copy of each block on the far side of the mirror plane. A block cannot
be truly mirrored, only rotated, so the definition says which rotation makes the copy look like a mirror image:
`<MirroringX>`, `<MirroringY>`, `<MirroringZ>` apply when the mirror plane is perpendicular to the block's own X
(right), Y (up) or Z (back) axis, whichever way the block was placed (decompiled `Sandbox.Game.dll`,
`MyCubeBuilderGizmo.MirrorGizmoSpace`, game build 26815036). Default `None`: the copy keeps the original's
orientation.

| Value | Rotation of the copy, about the block's own axes |
|---|---|
| `X`, `Y`, `Z` | 180° about that axis |
| `HalfX`, `HalfY`, `HalfZ` | −90° about that axis |
| `MinusHalfX`, `MinusHalfY`, `MinusHalfZ` | +90° about that axis |
| `<A>HalfY` (e.g. `XHalfY`) | 180° about A, then +90° about Y |
| `<A>HalfX`, `<A>HalfZ` | 180° about A, then −90° about X or Z |
| `<A>MinusHalfX`, `<A>MinusHalfZ` | 180° about A, then +90° about X or Z |
| `OffsetX`, `YThenOffsetX`, `ZThenOffsetX`, `…Odd` | as named, and the copy is also moved; not covered here |

Several values give the same rotation (`YHalfY` = `HalfY`). A block whose mirror image no rotation can produce
(anything with a handedness, a screen on one side) needs a mirrored copy of itself as a second definition, named
in `<MirroringBlock>`; the game then places that block instead.

- `tools/mwm_build.py` works the three values out from the model: it reflects the model's surface (materials kept
  apart) across each axis and prints the rotation that matches best, with how much matches, and warns when none
  does. On 200 random vanilla blocks without a `<MirroringBlock>`, vanilla's value matched as well as the best on
  539 of 600 axes, and 60 of 63 quarter-turn values; most of the rest are the `None`/`Z`/`Y` (X/Y/Z) set vanilla
  uses on 122 of those 200 blocks, often where another value fits the shape better (verified here; wheels and
  pistons look like deliberate choices). In game: a corner block (floor and two walls) with the printed
  `HalfY`/`XHalfY`/`MinusHalfY` mirrored correctly across all three planes in several orientations (verified here).

Snippets for these files are in `templates/sbc/`.
