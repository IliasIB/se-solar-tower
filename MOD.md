# Quasar: Solar Towers

What this mod is and the decisions specific to it. General Space Engineers knowledge belongs in `kb/`, not here.

## Identity

| | |
|---|---|
| Name | Quasar: Solar Towers |
| One-line summary | A modular solar power tower: a field of tracking heliostats heats a receiver, the tower stores the heat and runs a turbine day and night |
| SubtypeId prefix | `QST_` |
| Kinds | SBC, C# (session + block logic), models (scripted Blender, vanilla materials) |
| Platforms | Steam Workshop |
| DLC required | none |
| Created from framework | `/home/ilias/Repositories/se-modding` @ `60fdaf9` on 2026-12-04 |

## Projects

| Folder | Type | Deploys to |
|---|---|---|
| `QuasarSolarTowers/` | mod | `<data>/Mods/QuasarSolarTowers` |
<!-- tools/new_project.py add appends rows here -->

## Published

| Platform | ID | Visibility |
|---|---|---|
<!-- after the first publish: the IDs from modinfo.sbmi (also commit Content/modinfo.sbmi) -->

## Dependencies

| Mod | Workshop ID | Why |
|---|---|---|

## Vanilla definitions overridden

Each one replaces the whole vanilla definition and must be re-checked after game updates
(`python3 tools/sbc_find.py --diff <file>`).

| TypeId/SubtypeId | File | Why |
|---|---|---|

## Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-04 | Goal: bridge the gap between solar/wind and hydrogen/nuclear without mass-placing solar panels | The user's idea |
| 2026-12-04 | Modular tower: **base** 5×5×3 (power block: thermal storage + turbine, the electricity source), stackable **segments** 3×3×1, **receiver** 3×3×2 on top. No minimum or maximum height | Player creativity; a taller tower means more heliostats can see the receiver |
| 2026-12-04 | **Heliostat** 2×2×2 large blocks, mirror ≈4.5 m on an azimuth/elevation mount, aiming at the bisector of sun and receiver | Room to track and to stow inside its own cells; fewer, bigger mirrors perform better |
| 2026-12-04 | Heliostat output = sun visible (raycast) × line of sight to receiver (raycast) × cosine efficiency cos(½·angle sun–receiver) × distance falloff (hard max range) | Field layout is the puzzle that makes it fun |
| 2026-12-04 | Heliostats link automatically to the nearest visible receiver in range with the same owner/faction | Manual linking is busywork |
| 2026-12-04 | Receiver has a thermal intake cap; excess heat is wasted. Emissive glow follows intake / cap | No point overbuilding; readable feedback |
| 2026-12-04 | Stored heat lets the turbine run at night; turbine output follows demand up to its rating | The niche that solar panels + batteries do not fill |
| 2026-12-04 | All receivers and bases on one station share one heat pool (Claude's default, not objected to) | Simple, predictable |
| 2026-12-04 | Large grid only; static grids (stations) only | Small grid makes no sense; aiming at moving receivers is silly and costly |
| 2026-12-04 | Works in space, but the power block runs at ≈50 % efficiency in vacuum | Realistic (no cooling medium, radiators only); keeps solar panels the space option |
| 2026-12-04 | No consumables | Real plants run a closed loop; ice would make it a worse hydrogen engine |
| 2026-12-04 | Balance through component cost, heliostats the main limiter. Ores: iron, nickel, silicon, cobalt; no silver, gold, platinum, uranium. Measure: ore per MW between solar and reactor | Buildable early-mid game, not at the start |
| 2026-12-04 | Research: unlocked by vanilla research group 27 (every solar panel and wind turbine, DLC variants included) | "Build any solar panel or wind turbine first" |
| 2026-12-04 | Starting numbers (to tune in phase 5): ≈0.3–0.5 MW thermal per heliostat, 15–30 MW turbine, ≈40 % conversion | Between hydrogen engine and reactors |
| 2026-12-04 | Mirror tracking computed client-side from the sun direction; output computed server-side, staggered every ~100 ticks | Performance; no network traffic for animation |
| 2026-12-04 | Models made by Claude with Python in Blender, vanilla materials only; the user reviews renders | The user does not use Blender; image-to-3D AI gives unusable meshes for articulated SE blocks |
| 2026-12-04 | No dependencies: stowing and tracking rotate subparts from code, no Animation Engine | Avoid a dependency for every player |
| 2026-12-04 | Extras after v1: stowing at night/in storms, visible beams (transparent billboards, not lights), LCD app. Not planned: damage at the focal point | Keep v1 focused |
| 2026-12-04 | SubtypeId prefix `QST_`, project folder `QuasarSolarTowers`, Steam only | Chosen by the user |
| 2026-12-04 | Block types: base and heliostat `UpgradeModule` (on/off switch, no upgrades listed), receiver `TerminalBlock`, segment `CubeBlock` | Base: chosen by the user. Heliostat: an off switch parks it. Segment: no logic |
| 2026-12-04 | Turbine in power group `SolarPanels` (like wind turbines) | The grid uses it before batteries and reactors, so stored heat is not wasted while batteries discharge |
| 2026-12-04 | Heat pool = all receivers and bases on one grid; the heat is stored in the bases, split by capacity | Survives grid splits and merges without bookkeeping |
| 2026-12-04 | Heliostats draw no power and do not shade or block each other (their mirrors have no collision) in v1 | Simpler and cheaper; revisit if the field puzzle is too easy |
| 2026-12-04 | Phase 2 numbers: heliostat 0.4 MW heat, full strength to 150 m, 70 % at the 400 m limit; receiver cap 50 MW heat; turbine 20 MW, 40 % (20 % in vacuum); base stores 60 MWh heat. All in `Config.cs` | Starting points for phase 5 |
| 2026-12-04 | Base is a walk-in engine room after the user's sketch (`art/reference/base_engine_room.jpg`): doorway in the Front face, salt tanks at the back, turbine under a vertical steam-generator column, desk, cabinets, manifold; no mountpoints over the doorway | Chosen by the user (walk-in room, sketch + tanks) |
| 2026-12-04 | Base lights and screens use `Emissive4`, set by its script (white when the turbine can run, amber without heat, dark when off) | The game does not light `Emissive` on upgrade modules |
| 2026-12-04 | Models reuse vanilla parts (DLC included) wherever vanilla has them | The user, after reviewing the from-scratch base |

## Open questions

- Ideas for a space bridge, for a later expansion: beamed power from a planet tower to an orbital receiver; a
  solar dynamic dish block with radiators; a slow decay generator.
