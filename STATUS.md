# Status

**Last updated:** 2026-12-04 (phase 1 technical checks passed in game)

## State

| Area | State | Where |
|---|---|---|
| Projects | ◐ scaffolded | [MOD.md](MOD.md#projects) |
| Design | ✅ decided with the user | [MOD.md](MOD.md#decisions) |
| Content | ❌ none yet | |
| Tested in game | ❌ | |
| Published | ❌ | [MOD.md](MOD.md#published) |

## Next

The plan, by phase. Phase 1 comes first because it holds the risks that could sink the mod.

0. **Setup** ✅ mod copy, project `QuasarSolarTowers`, MOD.md, own remote.
1. **Technical checks** ✅ all passed in game with a throwaway test mod (removed); recipes in
   [kb/mod-scripting.md](kb/mod-scripting.md#recipes): sun direction, raycast to the sun, script-made power source
   on a `TerminalBlock` or `UpgradeModule`, nested subpart aiming (reflection hits the target), runtime emissive,
   line billboards, research group 27. Skipped by the user: switching a grid station/ship.
2. **Working system with placeholder boxes** (first choose the base's block type with the user: `UpgradeModule`
   keeps an on/off switch, `TerminalBlock` has none): heliostat, base, segment, receiver; auto-linking, raycasts, cosine
   efficiency, falloff, intake cap, storage, turbine on demand, vacuum penalty; storage saved with the world;
   multiplayer (server computes, clients see results); terminal detailed info.
3. **Visuals**: client-side mirror tracking, receiver glow.
4. **Real models** in order heliostat, receiver, segment, base: LODs, build stages, collision, icons; the user reviews
   renders.
5. **Balance**: ore-per-MW sheet against solar, wind, hydrogen engine, reactors; component costs; survival playtest.
6. **Release prep**: description, thumbnail, localisation. The user publishes.
7. **Extras**: stowing, beams (line billboards work from mods), LCD app.

## Waiting on the user

## Not verified yet

- `OnIsStaticChanged` fires when a grid switches station/ship.
- Multiplayer: what clients see of a script-made power source's output (phase 2).

## Upstream

General knowledge or tool fixes found in this mod that belong in the framework (`kb/`, `tools/`, `templates/`).
Carry them over with `tools/framework_sync.py push` when the user asks.

- `kb/sbc.md#how-definitions-link`: how research groups and research blocks link; vanilla group 27 = all solar panels
  and wind turbines; a mod's entries add to vanilla's, any one member unlocks (verified in survival).
- `kb/mod-scripting.md`: one `MyEntityComponentDescriptor` per class (the old "one per type" line was wrong), and the
  new *Recipes* section (sun direction, raycast to the sun, script-made power source, nested subparts and aiming
  them, runtime emissive, billboards).
- `kb/model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts`: a subpart model sits rotated 180° in its frame,
  the parent's dummy holds the opposite turn; scripts must keep the start matrices.
