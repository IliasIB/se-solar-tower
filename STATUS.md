# Status

**Last updated:** 2026-12-04 (phase 4: receiver and segment models built, not tested in game)

## State

| Area | State | Where |
|---|---|---|
| Projects | ◐ scaffolded | [MOD.md](MOD.md#projects) |
| Design | ✅ decided with the user | [MOD.md](MOD.md#decisions) |
| Content | ◐ heliostat, receiver and segment modelled, base still a placeholder, heat system in C# | `QuasarSolarTowers/`, `art/` |
| Tested in game | ◐ phases 2 and 3 in single player | |
| Published | ❌ | [MOD.md](MOD.md#published) |

## Next

The plan, by phase. Phase 1 comes first because it holds the risks that could sink the mod.

0. **Setup** ✅ mod copy, project `QuasarSolarTowers`, MOD.md, own remote.
1. **Technical checks** ✅ all passed in game with a throwaway test mod (removed); recipes in
   [kb/mod-scripting.md](kb/mod-scripting.md#recipes): sun direction, raycast to the sun, script-made power source
   on a `TerminalBlock` or `UpgradeModule`, nested subpart aiming (reflection hits the target), runtime emissive,
   line billboards, research group 27. Skipped by the user: switching a grid station/ship.
2. **Working system with placeholder boxes** ✅ in single player (multiplayer and vacuum not tested). Heliostat,
   base, segment, receiver; auto-linking, raycasts, cosine efficiency, falloff, intake cap, storage, turbine on
   demand, vacuum penalty; storage saved with the world; multiplayer through `MySync` fields; terminal detailed info.
3. **Visuals** ✅ in single player: client-side mirror tracking (slews ≈30°/s, parks face-up when off,
   without a receiver or with the sun below the horizon), receiver glow on `Emissive4` from intake / cap.
4. **Real models** ◐ heliostat ✅ in game (`art/heliostat.py`); receiver built, renders approved, not in game (`art/receiver.py`); segment built, not in game (`art/segment.py`); then base: LODs, build stages, collision, icons; the user reviews
   renders.
5. **Balance**: ore-per-MW sheet against solar, wind, hydrogen engine, reactors; component costs; survival playtest.
6. **Release prep**: description, thumbnail, localisation. The user publishes.
7. **Extras**: stowing, beams (line billboards work from mods), LCD app.

## Waiting on the user

- In-game test of the receiver model (steps in the log, 2026-12-04 receiver entry).
- Review of the segment renders, and its in-game test (steps in the log, 2026-12-04 segment entry).


## Not verified yet

- `OnIsStaticChanged` fires when a grid switches station/ship.
- Multiplayer: what clients see of a script-made power source's output; `MySync` fields in game logic components
  (decompiled only); a dedicated server or a second player is needed.
- Phase 2: the turbine's output under a large load (only 0.02 MW drawn in the test); efficiency in true vacuum
  (Mars gave 38 %, air density ≈0.9).

## Upstream

General knowledge or tool fixes found in this mod that belong in the framework (`kb/`, `tools/`, `templates/`).
Carry them over with `tools/framework_sync.py push` when the user asks.

- `kb/sbc.md#how-definitions-link`: how research groups and research blocks link; vanilla group 27 = all solar panels
  and wind turbines; a mod's entries add to vanilla's, any one member unlocks (verified in survival).
- `kb/mod-scripting.md`: one `MyEntityComponentDescriptor` per class (the old "one per type" line was wrong), and the
  new *Recipes* section (sun direction, raycast to the sun, script-made power source, nested subparts and aiming
  them, runtime emissive, billboards).
- `kb/mod-scripting.md#saving-and-syncing-data`: `MySync` fields in a game logic component are composed by the
  game (decompiled; not verified in game).
- `kb/mod-scripting.md` + `tools/check_mod.py`: `#pragma` makes the game refuse a mod's scripts; the MDK2 analyzer
  misses it, `check_mod.py` now flags it.
- `kb/model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts`: a subpart model sits rotated 180° in its frame,
  the parent's dummy holds the opposite turn; scripts must keep the start matrices.
- `kb/model-pipeline/mwmbuilder.md`: meshes need UVs (MwmBuilder `LogUVError`); a `subpart_` dummy below the origin
  read back negated once (cause unknown; dummies at the origin avoid it); a block whose main model does not fill its
  cells needs `<Size>`/`<MountPoints>` by hand.
- `tools/mwm_info.py`: its `bounds` line looks wrong (min above max on some axes); not looked into.
