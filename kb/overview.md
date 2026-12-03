# Overview: what can be modded

Space Engineers 1 modding has three fields, each with its own skills and tools
([wiki: Introduction to Modding](https://spaceengineers.wiki.gg/wiki/Modding/Introduction_to_Modding_Space_Engineers)).
A mod usually combines several.

## The fields

| Field | What it is | Can | Cannot | KB |
|---|---|---|---|---|
| **SBC (definitions)** | XML `.sbc` files in the mod's `Data/` folder | Add or change content within the existing framework: new blocks, items, recipes, weapons, planets, encounters, balance changes | Give anything behaviour the game does not already have for some block/item type | [sbc.md](sbc.md) |
| **Mod scripting (C#)** | `.cs` files the game compiles itself, against a whitelist | Change and extend game behaviour: new block logic, HUD, terminal controls, networking, world rules | Use anything outside the whitelist (threads, reflection, file system outside the game's storage), ship a `.dll` | [mod-scripting.md](mod-scripting.md) |
| **Assets** | Models (`.mwm`), textures (`.dds`), sounds (`.wav`/`.xwm`) | Give definitions a look and sound | Do anything on their own: an asset is only used when a definition, model or script references it | [assets.md](assets.md) |

Two more kinds of scripting sit beside these:

- **Programmable block (PB) scripts**: C# that runs inside the in-game Programmable Block, as a "ship computer".
  **Not mods**: players install them per block, they have a much smaller API and an instruction limit. They are
  still published to the Workshop. See [pb-scripting.md](pb-scripting.md).
- **Visual Scripting Tool (VST)**: a node editor, only for scenarios, and known to be buggy
  ([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Introduction_to_Modding_Space_Engineers)). The framework does
  not cover it.

**Plugins** (client-side DLLs loaded by a third-party loader) are not mods. Keen does not support them, they cannot
be published on the Workshop or mod.io, and the community Plugin Loader has been shut down
([wiki: Modding](https://spaceengineers.wiki.gg/wiki/Modding/plugins)). The framework does not build plugins.

## Which kind for which idea

| I want to… | You need | Framework project |
|---|---|---|
| Rebalance existing blocks/items (costs, power, speed, inventory) | SBC override of vanilla definitions | `mod` |
| Add a block that behaves like an existing type (another thruster, armor shape, light, container) | SBC + model | `mod` |
| Add a block that does something new | SBC + model + C# game logic on the block | `mod` |
| Add an item, component, recipe or ammo | SBC (+ icon, model) | `mod` |
| Change world rules, add HUD, chat commands, server config | C# session component | `mod` |
| Add sounds, LCD textures, skybox, voxel materials, planets | SBC + assets | `mod` |
| Automate a ship with a script players put in a programmable block | PB script | `pbscript` |
| Add an LCD "app" selectable on screens | C# text surface script (TSS) in a mod ([wiki recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/LCD_App_Mod_Script)) | `mod` |

## Hard limits worth knowing up front

- **Modded armor shapes cannot deform** and do not connect textures across blocks; add them as normal `CubeBlock`s
  ([wiki: Armor Block recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/Armor_Block)).
- **`TypeId` cannot be invented.** A new block or item must use an existing type; only `SubtypeId` is free
  ([sbc.md](sbc.md#identity-typeid-and-subtypeid)).
- **Some definitions cannot be overridden at all** (decals, emissive colours) and some are not designed to be
  modded ([sbc.md](sbc.md#override-behaviour)).
- **Mods cannot ship compiled code.** Only `.cs` source, compiled by the game against the whitelist
  ([mod-scripting.md](mod-scripting.md#how-the-game-uses-scripts)).
- **Max 128 visible voxel materials** in total, with vanilla using about half
  ([wiki: Assets](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Assets)).
- **Main menu scenes, controller schemes and `Screens/*.gsc`** are not loadable from mods
  ([sbc.md](sbc.md#not-moddable)).

## Framework mods (dependencies)

Many effects are easier through community **framework mods** that other mods depend on: partial SBC edits
(ModAdjusterV2), NPC spawning (Modular Encounters Systems), weapon systems (WeaponCore/CoreSystems), HUD text
(Text HUD API), animations (Animation Engine), and more. The full, current list with Workshop links is on the
[wiki: Modding Tools](https://spaceengineers.wiki.gg/wiki/Modding/Tools#Framework_mods). A dependency becomes a
requirement for every player of the mod; record it in the copy's `MOD.md`.
