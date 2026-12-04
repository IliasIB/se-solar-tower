# Mod scripting (C#)

C# mods change game behaviour. Not to be confused with PB scripts ([pb-scripting.md](pb-scripting.md)). Main sources:
[wiki: Mod Programming Intro](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Intro), the
[Modding Reference: Programming](https://spaceengineers.wiki.gg/wiki/Modding/Reference#Mod_Programming_Reference)
pages, and the comments in [THDigi's examples](https://github.com/THDigi/SE-ModScript-Examples/tree/master/Data/Scripts/Examples/BasicExample_GameLogicAndSession)
(CC BY-NC-SA 4.0: read and link, do not copy into templates).

## How the game uses scripts

- The game compiles the mod's `.cs` files itself on world load, after checking every used type and member against a
  **whitelist**. Mods cannot ship `.dll`/`.exe`; the game would not load them, and moderators delete such uploads.
- Sources live in `Data/Scripts/<ModName>/` ([mod-structure.md](mod-structure.md)). In an MDK2 project you put
  `.cs` files in the project and MDK2 places them there.
- **C# language version 6.** MDK2's project templates set `<LangVersion>6</LangVersion>`; newer syntax (pattern
  matching, tuples, `out var`, local functions) will not compile in game. Target framework is .NET Framework 4.8.
- **No `#pragma`.** The game's compiler refuses the whole mod with `The language element '#pragma warning' is
  prohibited` (verified here in the game log, game version 01_211_019), and the MDK2 analyzer does not flag it on
  `dotnet build`; `tools/check_mod.py` does. To silence CS0649 on `MySync` fields, initialise them to `null`.
- **Every client and the server run the mod's scripts.** Check `MyAPIGateway.Session.IsServer`/`MyAPIGateway.Multiplayer`
  before doing authoritative work, and never trust data from clients.
- **Compiler symbols:** `#if VERSION_205`-style conditions let one mod support several game versions
  ([Keen forum guide](https://forum.keenswh.com/threads/modding-guide-new-features-nov-2017.7398266/)).

## The whitelist

- Generated list with the .NET parts: [wiki: Mod Programming Whitelist](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Whitelist)
  (last checked there for game v1.211.017). Source in the game: `MySandboxGame.InitIlChecker()` and
  `MySpaceGameDefaultIlChecker.InitIlChecker()`.
- In short: core types, collections, LINQ, `System.Text`, regex, `Math`, `Random`, `Stopwatch`, `BinaryReader`/`Writer`,
  some `Interlocked`/`Monitor` from .NET; the `Sandbox.ModAPI*`, `VRage.Game.ModAPI*`, `VRageMath` namespaces and
  individually listed game types. **No** threads (use `MyAPIGateway.Parallel`), no reflection beyond a few members,
  no direct file or network I/O.
- **Real-time check:** the MDK2 mod analyzer (`Mal.Mdk2.ModAnalyzers`) flags non-whitelisted code in the IDE and on
  `dotnet build`. Test it by writing `System.Threading.Thread t;`: it must be flagged
  ([wiki: Setup Visual Studio](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Setup_Visual_Studio)).
- API docs: [official](https://keensoftwarehouse.github.io/SpaceEngineersModAPI/api/index.html) (incomplete) and
  [community](https://malforge.github.io/spaceengineers/modapi/) (should be complete). Neither lists whitelisted
  .NET types. For undocumented behaviour, decompile the game (`ilspycmd` on `Bin64/Sandbox.Game.dll` etc.,
  [wiki: Exploring game code](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Programming/Exploring_the_game_code)).
- **Do not `using` the `…Ingame` namespaces.** They hold the PB versions of the same interface names and cause
  ambiguity errors that show up only in game. Alias a single type instead:
  `using MyShipConnectorStatus = Sandbox.ModAPI.Ingame.MyShipConnectorStatus;`.

## Entry points

The two common ones (templates in `templates/cs/`):

| Entry point | Base class + attribute | Lives | Use for |
|---|---|---|---|
| **Session component** | `MySessionComponentBase` + `[MySessionComponentDescriptor(MyUpdateOrder.…)]` | World load → unload, one instance | Global logic, event hooks, network handlers, config, HUD |
| **Game logic component** | `MyGameLogicComponent` + `[MyEntityComponentDescriptor(typeof(MyObjectBuilder_<TypeId>), false, "Subtype", …)]` | One per matching entity (block, hand item) | Per-block behaviour |

Facts from THDigi's example comments (not otherwise verified here):

- Session: `LoadData()` is among the earliest points; `BeforeStart()` runs before the world starts updating;
  `UnloadData()` on world exit must undo every event hook and clear the static `Instance`.
  `UpdateBeforeSimulation`/`Simulation`/`AfterSimulation` run 60×/s when not paused, and only if the matching
  `MyUpdateOrder` flag is in the descriptor. `HandleInput()` and `Draw()` run every frame regardless; `Draw()` is
  the only place the camera matrix is current.
- Exceptions in `LoadData()`/`UnloadData()` are swallowed and kick the player to the menu **without** calling other
  mods' `UnloadData()`, leaving hooks behind in the next world. Wrap them in try/catch and rethrow as
  `ModCrashedException(e, ModContext)` on the next update, which names the mod in the crash window.
- Game logic: the descriptor type is the **entity** object builder (`MyObjectBuilder_BatteryBlock`), never a
  `…Definition` one. Second argument: always `false`. No subtypes = every block of that type.
- `Init()` can run off the main thread: set `NeedsUpdate |= MyEntityUpdateEnum.BEFORE_NEXT_FRAME` and do the work in
  `UpdateOnceBeforeFrame()`. Skip grids with `CubeGrid.Physics == null` (projections, paste previews).
- Update flags: `EACH_FRAME`, `EACH_10TH_FRAME`, `EACH_100TH_FRAME` enable the matching `Update…` methods.
- Game logic does not attach reliably to grids on MP clients, sometimes to characters, and not to custom turret
  controllers, solar panels or oxygen farms (they replace their game logic). Track those entities from a session
  component instead.
- Get a block's logic from elsewhere with `entity.GameLogic?.GetAs<YourLogic>()`.
- **One descriptor per class.** `MyEntityComponentDescriptor` has `AttributeUsage(AttributeTargets.Class)` without
  `AllowMultiple` (decompiled `VRage.Game.dll`), so a second one is compile error CS0579. For several block types,
  put the logic in an abstract base class and give each type an empty subclass with its own descriptor (verified
  here: compiles and passes the MDK2 analyzer; that the game attaches each subclass is not verified).

Other entry points: text surface scripts (LCD apps, `MyTSSCommon`,
[wiki recipe](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Recipes/LCD_App_Mod_Script)), terminal controls
(`MyAPIGateway.TerminalControls`), and hidden session components retrieved with `TryGetComponentByInterfaceType()`
([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Session_Components)).

## Recipes

Verified here in game with a throwaway test mod (game version 01_211_019) unless marked otherwise.

- **Sun direction:** `Sandbox.Game.MyVisualScriptLogicProvider.GetSunDirection()` returns the unit vector towards
  the sun (`MySector.SunProperties.SunDirectionNormalized`, decompiled `Sandbox.Game.dll`). Whitelisted for mods. It
  is one direction for the whole world (planets do not rotate); day and night on a planet come from the planet
  being in the way. A line drawn along it pointed at the sun in game.
- **Is the sun visible from a point:** `MyAPIGateway.Physics.CastLongRay(from, from + sun * 100000, out hit, true)`
  returns false when nothing is in the way; at night or behind a wall it hits the blocker (voxels and grids).
- **A power source made by a script:** the grid adds a block's `MyResourceSourceComponent` to its power system when
  the block joins the grid's systems (`MyCubeGridSystems.RegisterInSystems`, decompiled), for any block class but
  plain `MyCubeBlock`. So in the logic component's `Init`: `new MyResourceSourceComponent()`, `Init(` a resource
  distribution group from `ResourceDistributionGroups.sbc` (e.g. `Reactors`) `, new MyResourceSourceInfo {
  ResourceTypeId = MyResourceDistributorComponent.ElectricityId, DefinedOutput = <MW>, … })`, then
  `Entity.Components.Add(source)`. Change `SetMaxOutputByType(...)` at runtime; the grid draws what it needs up to
  that, readable as `CurrentOutput`. Worked on a `TerminalBlock` and an `UpgradeModule` (which keeps its on/off):
  loads ran and output fell to 0 when the script set 0. Use a block type without its own source, since a container
  holds one component per type. Multiplayer (clients' view of that output) not verified.
- **Rotating subparts, nested:** `block.TryGetSubpart("Name", out MyEntitySubpart sp)`, and on that subpart again
  for a child subpart; keep its starting `PositionComp.LocalMatrixRef` and each frame
  `PositionComp.SetLocalMatrix(ref m)` with `m = Matrix.CreateRotationY(a) * start` (rotation about the subpart's own
  origin; local Forward is −Z, Up +Y). Keep the start matrix whole, rotation included: it can hold a 180° turn
  that matches how the subpart's mesh sits, so a mesh built facing Blender's front faces the subpart's local
  Backward ([model-pipeline/mwmbuilder.md](model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts)). Subparts are
  recreated when the model changes (build stage, damage): look them up again when `Closed`.
- **Aiming an azimuth/elevation mount** (two nested subparts from `mwm_build.py`, as above): with `d` the wanted
  direction of the front in the block's axes (`Vector3D.TransformNormal(dir, MatrixD.Transpose(block.WorldMatrix))`),
  `az = atan2(-d.X, -d.Z)`, `el = -asin(d.Y)`, outer `m = CreateRotationY(az) * outerStart`, inner
  `m = CreateRotationX(el) * innerStart`; the front is then the inner subpart's `WorldMatrix.Backward`. For a
  mirror reflecting the sun at a target, `dir = normalize(sun + normalize(target - mirror))`. Verified here: the
  reflected ray `r = 2(n·s)n − s` hit the target at several sun heights.
- **Emissive at runtime:** `subpart.SetEmissiveParts("<material>", color, intensity)` (also on blocks) changes the
  glow every frame; tested with the vanilla material `Emissive4` pulsing 0–1. Avoid `Emissive` and `Display`: the
  game sets those on blocks and their subparts itself (`MyCubeBlock.GetDefaultEmissiveParts`, decompiled).
- **Line billboards:** `MyTransparentGeometry.AddLineBillboard(MyStringId.GetOrCompute("Square"), color, origin,
  direction, length, thickness)` in a session component's `Draw()` draws for that frame. So mods may draw beams.
- **Static grid:** `IMyCubeGrid.IsStatic` (shown correctly in game); `OnIsStaticChanged` not verified.

## Performance

- Everything runs on the main thread within the 16.67 ms tick, shared with the game, other mods and PBs.
  Avoid per-tick allocations; reuse collections.
- **Injected profiler:** the game wraps every mod-defined method, constructor, custom property and lambda in
  profiling code (auto-properties excepted). Cheap, but it adds up in code called hundreds of times per tick. Results
  show in Shift+F1 and blame mods, including their load time
  ([wiki: Injected Profiler](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Injected_Profiler)).
- Finding entities in an area: `MyGamePruningStructure` (AABB trees), not loops over all entities
  ([wiki](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Find_objects_in_an_area)).

## Saving and syncing data

([wiki: Save and Sync](https://spaceengineers.wiki.gg/wiki/Modding/Reference/Programming/Save_and_Sync))

| Method | Saves | Syncs | Scope | Notes |
|---|---|---|---|---|
| `CustomData` | yes | yes | terminal block | Player-visible; use `MyIni` for compatibility. `CustomDataChanged` does not fire for the player who edited it |
| `MyModStorageComponent` (`Entity.Storage[guid]`) | yes | sent with the entity | any entity | Claim the GUID in an `.sbc` (`templates/sbc/ModStorageGuid.sbc`), or the game strips it. Shared with all mods on that entity |
| `MyObjectBuilder_ModCustomComponent` via `Serialize`/`Deserialize` | yes | no | entity component | Stub on the wiki, untested there |
| `MySync<T, SyncDirection>` fields | no | yes | block | Blittable types (bool, int, float, double, enum, Color, Vector3, MyFixedPoint); 64 per block **shared with the block's own**. Declare them as fields of the game logic component (left unset or `= null`): when a component is added to a block (`MySyncedBlock`, every terminal block), `MyEntityComponentBase.OnAddedToContainer` appends the component's sync fields to the block's (`SyncType.Append` → `SyncHelpers.Compose`, decompiled `VRage.Game.dll`/`VRage.dll`), so they exist from `UpdateOnceBeforeFrame` on. `ValueChanged` fires for local sets and received values. In game not verified |
| Packets: `MyAPIGateway.Multiplayer.RegisterSecureMessageHandler(channelId, …)` | no | yes | anything | Channel IDs are game-wide: pick a distinctive one. Register/unregister in a session component. Validate on the server |
| `MyAPIGateway.Utilities.SetVariable/GetVariable` | world `Sandbox.sbc` | sent to joining clients | world | For server config that clients need early |
| `Read/WriteFileIn{Global,Local,World}Storage` | files | no | machine or world | `Storage/` (global), `Storage/<id>.sbm_<ScriptFolder>/` (local), `<world>/Storage/…` (world, not copied by world backups). No subfolders. `ModLocation` and `GameContent` are read-only |

## Debugging

- Errors with a stack trace go to the game log ([testing.md](testing.md)); `MyLog.Default.WriteLine(…)` writes there
  too. `MyAPIGateway.Utilities.ShowNotification(text, ms)` and `ShowMessage` give in-game feedback.
- Breakpoints need a plugin (Mod Debug Build), which this framework does not use ([tools.md](tools.md#not-used)).
- After an error that returns to the main menu, restart the game: script hooks stay attached
  ([wiki: Troubleshooting](https://spaceengineers.wiki.gg/wiki/Modding/Troubleshooting)).
