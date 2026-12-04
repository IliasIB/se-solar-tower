# Status

**Last updated:** 2026-12-04 (mod created, design decided, plan written, pushed)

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
1. **Technical checks**, each a throwaway `ZZTest*` mod loaded in game:
   - read the sun direction from a script (essential);
   - a block type for the base whose electrical output a script can set (not SolarPanel: it replaces its game logic,
     [kb/mod-scripting.md](kb/mod-scripting.md));
   - rotate subparts from a script; change emissive intensity at runtime;
   - a mod's `ResearchBlocks` entry unlocked by vanilla group 27 (adds to vanilla, and any one member unlocks it);
   - restrict function to static grids.
2. **Working system with placeholder boxes**: heliostat, base, segment, receiver; auto-linking, raycasts, cosine
   efficiency, falloff, intake cap, storage, turbine on demand, vacuum penalty; storage saved with the world;
   multiplayer (server computes, clients see results); terminal detailed info.
3. **Visuals**: client-side mirror tracking, receiver glow.
4. **Real models** in order heliostat, receiver, segment, base: LODs, build stages, collision, icons; the user reviews
   renders.
5. **Balance**: ore-per-MW sheet against solar, wind, hydrogen engine, reactors; component costs; survival playtest.
6. **Release prep**: description, thumbnail, localisation. The user publishes.
7. **Extras**: stowing, beams (check first that billboards are allowed to mods), LCD app.

## Waiting on the user

## Not verified yet

- That scripts can read the sun direction (phase 1).
- That a mod's `ResearchBlocks` entries add to vanilla's and that building any member of group 27 unlocks them.
- That mods may draw transparent billboards (beams, extra).

## Upstream

General knowledge or tool fixes found in this mod that belong in the framework (`kb/`, `tools/`, `templates/`).
Carry them over with `tools/framework_sync.py push` when the user asks.

- `kb/sbc.md#how-definitions-link`: how research groups and research blocks link; vanilla group 27 = all solar panels
  and wind turbines (merge behaviour not verified).
