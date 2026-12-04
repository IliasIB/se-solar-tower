"""A test block that uses every part of the library: for review renders and an in-game check of the parts
(shading, decals, grating, emissive, collision).

    blender -b --factory-startup --python tools/blender_parts/showcase.py -- <out folder>

Writes <out folder>/ZZTestParts.blend: a 3x2x3 large-grid block (7.5 x 7.5 x 5 m, centred on the origin, floor at
z = -2.5), laid out as a small plant room: a back wall of panels with vents, a hatch, lights and decals; a tank with
fins and wrapped decals; a pipe run with bends, flanges, bands, a valve and wall clamps; hoses; a cabinet; a
platform of grating with stairs, railing and a ladder; corner beams with gussets. Build it like any model:

    python3 tools/mwm_build.py <out folder>/ZZTestParts.blend --out <mod>/Models --icon <file>.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from blender_parts import (DARK, DARKER, PAINT, STEEL, YELLOW, R, T, box, collection, cyl, frame,  # noqa: E402
                           save, reset)
from blender_parts import decals, greebles, lights, panels, pipes, walkways  # noqa: E402

HALF, FLOOR, TOP = 3.75, -2.5, 2.5


def build(c):
    # Floor and corner beams
    box(c, "Floor", (2 * HALF, 2 * HALF, 0.2), (0, 0, FLOOR + 0.1), DARKER, bevel=0.03)
    decals.band(c, "FloorEdge", "rivets_a", 2 * HALF - 0.1, 0.04, m=T(0, -HALF + 0.08, FLOOR + 0.2))
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        x, y = sx * (HALF - 0.15), sy * (HALF - 0.15)
        panels.beam(c, f"Post{i}", (x, y, FLOOR + 0.2), (x, y, TOP), size=0.3)
        # In the side wall's plane, legs inward along X and up the post
        panels.gusset(c, f"Gusset{i}", 0.5, m=frame((sx * (HALF - 0.3), y, FLOOR + 0.2), (0, sx, 0), y=(0, 0, 1))
                      @ T(0, 0, -0.015))
    panels.beam(c, "TopBack", (-HALF + 0.3, HALF - 0.15, TOP - 0.15), (HALF - 0.3, HALF - 0.15, TOP - 0.15), size=0.3)

    # Back wall (faces Front, -Y): panel grid, vent, hatch, light strip, decals
    wall = frame((0, HALF - 0.3, 0), (0, -1, 0), y=(0, 0, 1))      # panel convention: local +Z towards Front
    panels.panel_grid(c, "Wall", 6.6, 4.4, 4, 3, t=0.06, m=wall @ T(0, -0.1, 0))
    greebles.vent(c, "Vent", 1.2, 0.6, m=wall @ T(-2.0, 1.2, 0.06))
    greebles.hatch(c, "Hatch", 1.0, 1.6, m=wall @ T(2.1, -1.0, 0.06))
    lights.strip(c, "Strip", 2.4, m=wall @ T(0, 1.95, 0.06))
    for k, x in enumerate((-0.6, -0.45, -0.3)):
        lights.indicator(c, f"Lamp{k}", m=wall @ T(x, 0.6, 0.06))
    decals.decal(c, "DecalDanger", "danger_high_voltage", width=0.6, m=wall @ T(0.6, 0.55, 0.06))
    decals.decal(c, "DecalGauge", "gauge", width=0.3, m=wall @ T(-0.1, 0.55, 0.06))
    decals.decal(c, "DecalVentPanel", "vent_panel", height=0.8, m=wall @ T(-2.0, 0.1, 0.06))
    decals.decal(c, "DecalControl", "control_box", height=0.5, mat="Atlas3_Colorable", m=wall @ T(-0.9, 0.55, 0.06))
    decals.decal(c, "DecalSocket", "socket_large", width=0.3, m=wall @ T(1.3, 0.55, 0.06))
    decals.decal(c, "DecalChevron", "chevron_3", width=0.25, m=wall @ T(2.1, 0.3, 0.06))
    decals.band(c, "WallWeld", "weld", 6.4, 0.06, m=wall @ T(0, -1.95, 0.065))

    # Tank on the left (+X) with fins round its foot and wrapped decals
    tx, ty = 2.2, 0.6
    cyl(c, "Tank", 0.9, 3.0, (tx, ty, FLOOR + 0.2 + 1.5), mat=PAINT, segs=32, bevel=0.06)
    cyl(c, "TankCap", 0.9, 0.3, (tx, ty, FLOOR + 3.35), mat=PAINT, segs=32, r2=0.45, bevel=0.03)
    greebles.fins_radial(c, "TankFins", 0.88, 1.15, 0.6, 20, m=T(tx, ty, FLOOR + 0.2))
    for k, z in enumerate((0.9, 2.3)):
        cyl(c, f"TankBand{k}", 0.93, 0.08, (tx, ty, FLOOR + 0.2 + z), mat=DARK, segs=32)
    decals.decal_on_cylinder(c, "TankDecal", "hazard_electric", 0.9, -math.pi / 2, FLOOR + 1.8, 0.4, m=T(tx, ty, 0))
    decals.decal_on_cylinder(c, "TankDecal2", "plate_6_bolts", 0.9, -math.pi * 0.8, FLOOR + 1.7, 0.25, m=T(tx, ty, 0))

    # Pipe run from the tank's top over to the back wall and down, with flanges, bands, a valve and clamps
    run = [(tx, ty, FLOOR + 3.5), (tx, ty, 1.6), (0.0, ty, 1.6), (0.0, 2.9, 1.6), (0.0, 2.9, FLOOR + 0.6),
           (-1.5, 2.9, FLOOR + 0.6)]
    pipes.pipe(c, "Pipe", run, 0.12, PAINT, bend_r=0.35)
    pipes.flange(c, "PipeFlange0", (1.1, ty, 1.6), (1, 0, 0), 0.12)
    pipes.flange(c, "PipeFlange1", (0.0, 2.9, 0.0), (0, 0, 1), 0.12)
    pipes.band(c, "PipeBand0", (0.0, 1.5, 1.6), (0, 1, 0), 0.12)
    pipes.band(c, "PipeBand1", (-0.8, 2.9, FLOOR + 0.6), (1, 0, 0), 0.12, mat="PaintedMetal_Colorable")
    pipes.valve(c, "Valve", (0.0, 2.9, -1.0), (0, 0, 1), 0.12, up=(0, -1, 0))
    for k, z in enumerate((0.8, -1.8)):
        pipes.clamp(c, f"Clamp{k}", (0.0, 2.9, z), (0, 0, 1), 0.12, (0, HALF - 0.3 - 0.06 - 2.9, 0))
    pipes.collar(c, "PipeCollar", (-1.5, 2.9, FLOOR + 0.6), (1, 0, 0), 0.12)
    pipes.hose(c, "Hose0", [(-1.5, 2.9, FLOOR + 0.6), (-2.2, 2.4, FLOOR + 0.35), (-2.6, 1.6, FLOOR + 0.5),
                            (-2.5, 1.0, FLOOR + 1.1)], 0.04)
    pipes.hose(c, "Hose1", [(-1.4, 2.95, FLOOR + 0.75), (-2.0, 2.6, FLOOR + 1.3), (-2.45, 1.05, FLOOR + 1.15)], 0.025,
               mat="Rubber")

    # Cabinet with a piston-driven lid beside it (front right)
    greebles.cabinet(c, "Cabinet", 0.9, 1.9, 0.5, m=T(-2.5, 0.8, FLOOR + 0.2) @ R(-math.pi / 2))
    greebles.piston(c, "Piston", (-1.6, -1.0, FLOOR + 0.3), (-1.6, -0.2, FLOOR + 1.4), 0.06)

    # Platform of grating at the front left on four legs, with stairs, railing and a ladder
    px, py, pz = 1.6, -2.5, FLOOR + 1.6
    walkways.grating(c, "Platform", 2.6, 2.0, m=T(px, py, pz))
    for k, (dx, dy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        box(c, f"Leg{k}", (0.12, 0.12, pz - FLOOR - 0.26), (px + dx * 1.2, py + dy * 0.9, (pz + FLOOR + 0.14) / 2),
            DARKER, bevel=0.01)
    walkways.railing(c, "PlatformRail", [(px - 1.25, py - 0.95, pz), (px + 1.25, py - 0.95, pz),
                                          (px + 1.25, py + 0.95, pz)])
    walkways.stairs(c, "Stairs", (-1.3, py, FLOOR + 0.2), (px - 1.3, py, pz), width=0.8)
    walkways.ladder(c, "Ladder", (px + 1.55, py + 0.3, FLOOR + 0.2), (px + 1.55, py + 0.3, pz + 1.0), wall=(-1, 0, 0))
    lights.floodlight(c, "Flood", m=frame((px + 1.15, py - 0.85, pz + 1.15), (-0.4, 0.4, -0.6)))
    greebles.bolt_row(c, "PlatformBolts", 2.4, 12, m=T(px, py - 1.0, pz + 0.002))
    decals.band(c, "PlatformStripe", "line_b", 2.5, 0.05, mat="PanelingDarker", m=T(px, py - 0.9, pz + 0.001))


def collisions(c):
    box(c, "ColFloor", (2 * HALF, 2 * HALF, 0.2), (0, 0, FLOOR + 0.1), collision=True)
    box(c, "ColWall", (6.9, 0.3, 4.8), (0, HALF - 0.3, 0.1), collision=True)
    cyl(c, "ColTank", 1.15, 3.3, (2.2, 0.6, FLOOR + 1.85), segs=16, collision=True)
    box(c, "ColPlatform", (2.6, 2.0, 0.06), (1.6, -2.5, FLOOR + 1.57), collision=True)
    box(c, "ColCabinet", (0.5, 0.9, 1.9), (-2.5, 0.8, FLOOR + 1.15), collision=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else os.getcwd()
    reset()
    main = collection("Main")
    build(main)
    collisions(main)
    save("ZZTestParts", out)
