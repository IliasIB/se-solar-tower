# Detailing: what makes a block model look like vanilla

How the game's own detailed blocks get their look, and what a model needs to match them. Measured here on the
Heavy Industry DLC's industrial refinery (`LargeRefineryIndustrial`, 2×4×2) and industrial assembler
(`LargeAssemblerIndustrial`, 1×2×2) with `tools/mwm_info.py` and `tools/mwm_import.py`, rendered in Blender, game
build 26815036, unless a line says otherwise.

## Triangle budget and LODs

| Model | LOD0 | LOD1 | LOD2 | LOD3 | LOD distances |
|---|---|---|---|---|---|
| Industrial refinery (16 cells) | 168 745 | 95 515 | 33 350 | 12 116 | 8 / 45 / 90 m |
| Industrial assembler (4 cells) | 68 010 | 44 564 | 17 993 | 8 060 | 8 / 25 / 45 m |
| Refinery, base game (3×3×5) | | | | | 10 / 60 / 150 m |

LOD0 is only drawn within about 8–10 m, so it can carry a lot of small detail. The first LOD halves it, the last is
a tenth or less. Medium model quality never shows LOD0 ([model-pipeline.md](../model-pipeline.md#checking-a-model-in-game)).

## Where the detail comes from

1. **Bevels and smooth shading on everything.** All of the refinery's faces are smooth-shaded with custom normals;
   panel edges are rounded bevels, so every edge catches a highlight. Flat-shaded boxes with sharp edges are what
   makes a model look home-made.
2. **Panels, not boxes.** Surfaces are built from separate plates with gaps (seams) between them, chamfered
   corners (octagonal outlines), recessed insets and raised lips. Frames are chunky chamfered beams with an inset
   groove.
3. **Pipe work.** Pipes run in smooth bends (not mitred joints), with bolted flanges (a ring, a gasket band, a
   ring of bolt heads), coloured bands, clamps holding them to a wall or beam, T-joints with reinforcing collars,
   and thin flexible hoses in loops.
4. **Mechanical clutter.** Radial cooling fins, vent slots in a row, grilles, handles, hinges, hatches with a
   yellow frame, small cabinets.
5. **Accents.** A few vanilla materials beyond the paint: `PaintedMetal_Yellow` (hazard, frames, handles),
   `Chrome`, `Metal_Dull`/`Metal_Shiny`, `Rubber`, `BlackMattePlastic`, `Grating` (alpha-masked walkway floors),
   `GlassOutside`/`GlassInside`, `Emissive` (light strips and indicator lights). All are in the Mod SDK material
   library, so `tools/mwm_build.py` accepts them (checked against `OriginalContent/Materials/Materials.xml`).
6. **Walkways.** Grating floors, stairs and railings with posts give scale.
7. **Decals** (next section): most of the small surface detail is not geometry at all.

## Decals

A decal is a flat cut-out mesh a little above the surface, UV-mapped into a shared atlas texture. Its material is
a library material of technique `DECAL_CUTOUT` (alpha mask), so it costs a few triangles and no texture memory of
its own. The refinery has about 8 900 decal faces, the assembler about 4 600.

| Material | Atlas (`Textures/Models/Cubes/`) | What is on it |
|---|---|---|
| `Atlas3_Darker`, `Atlas3_Colorable`, `Atlas3_Chrome` | `Atlas3_*_cm.dds` | Greebles with depth baked into the normal map: round vents, grilles, hatches, access panels, buttons, sockets, hex bolts, perforated plates, slots |
| `Atlas4_Darker`, `Atlas4_Colorable` | `Atlas4_*_cm.dds` | More greebles of the same kind |
| `Atlas1`, `Atlas1Colorable` | `Atlas1_cm.dds` | Older greebles |
| `PanelingColorable`, `PanelingDarker`, `Decals` | `Decals_Atlas_A_01/02_cm.dds` | Seam and panel lines, rivet and weld strips (long tileable bands), scratches, warning signs, a pressure gauge, chevrons |
| `ButtonsAtlas_Darker` | `ButtonsAtlas_Darker_cm.dds` | Buttons and small controls |
| `TextAtlas` | `TextAtlas_cm.dds` | Labels |

- **Not DLC.** The atlases are base-game textures: `Atlas3_Darker` appears in 842 vanilla models, among them the
  cargo container; `PanelingColorable` in 537; the base-game refinery and assembler use the paneling ones
  (counted with `grep` over `Content/Models/**/*_LOD0.mwm`).
- **Offset.** Decals sit 0.3–4 mm above the surface beneath them, typically 1–2 mm (median per material, measured
  by casting a ray back from each decal face to the nearest solid face).
- **On curved surfaces** a decal is cut into many small faces that follow the surface (median decal face 1–50 cm²).
- `Colorable` variants take the block's paint colour; `Darker` ones stay dark.

- **Building one.** A decal needs nothing beyond the material name (`MaterialRef`) and UVs inside its motif's
  rectangle: `tools/mwm_build.py` builds decals of `Atlas3_*` and `Paneling*` with no warning (verified here; not yet
  checked in game). The motif rectangles, measured on the alpha masks, are named in `tools/blender_parts/decals.py`;
  the three `Atlas3_*` materials share one layout, as do `PanelingColorable`, `PanelingDarker` and `Decals`.
- **Emissive.** The `Emissive` material's atlas (`EmissiveAtlas_add`) has an even emissive channel (about 0.35
  everywhere), so any UV glows the same; its colour map has scan lines in the upper half and a smooth glow in the
  lower half (verified here by converting the textures).

## Using vanilla models as references

- A mod that uses a DLC block's mesh, original or derived, must be flagged as needing that DLC
  ([publishing.md](../publishing.md#dlc-content)); both blocks above are Heavy Industry DLC.
- This framework's choice ([decisions.md](../decisions.md)): where a vanilla model already has the part (tanks,
  desks, lockers, pipes, light fixtures, doors, floors), the library takes it from the vanilla mesh (DLC ones
  included, flagged as above) rather than recreating it in code; code-made parts are for what vanilla lacks.
- To study one: `python3 tools/mwm_import.py --block <SubtypeId> --out <scratch>.blend`, then render it with each
  material in its own colour to see where accents and decals sit.

## The parts library

`tools/blender_parts/` recreates the details above as functions for scripted Blender models: rounded and
weighted-normal shading on every mesh, pipe runs with bends and flanges, panel grids, hatches, vents, walkways, lights
and decals ([tools/README.md](../../tools/README.md)). Its `showcase.py` builds a test block that uses all of them.
