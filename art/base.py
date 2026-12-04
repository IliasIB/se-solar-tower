"""Tower base model: the power block under the tower, a walk-in engine room, with LODs and build stages.

Run headless; writes .blend files into art/models/:

    blender -b --factory-startup --python art/base.py

Axes as tools/mwm_build.py reads them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up; the block (5x3x5
large cells, 12.5 x 12.5 x 7.5 m) is centred on the origin, so its bottom is at z = -3.75 and its roof at 3.75.

An enclosed engine room after the user's sketch (art/reference/base_engine_room.jpg): panelled walls with a doorway
in the Front face, a ramp up to the floor. Inside, after the power block of a molten-salt plant: the hot (Left, bare
cladding) and cold (Right, painted) salt tanks against the back wall, the tower's two risers coming down through the
ceiling into them; in the middle a steam turbine and generator on a pedestal, the steam generator a vertical column
hanging from the ceiling onto the turbine, salt pipes from the tanks to it under the ceiling. In front: an operator's
desk with screens, a row of cabinets along the Left wall, a pump and valve manifold on the Right wall. A ceiling grid
of beams with light strips. Outside: panelled walls, vents, the roof deck the tower stands on, condenser fans.

Lights and screens use `Emissive4`, set by TowerBaseLogic (the game does not light `Emissive` on upgrade modules).

Build (from the repo root):

    O=QuasarSolarTowers/Content/Models/QST
    python3 tools/mwm_build.py art/models/QST_LG_TowerBase.blend --out $O \\
        --icon QuasarSolarTowers/Content/Textures/GUI/Icons/QST_LG_TowerBase.dds
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import (DARK, DARKER, GLOW, PAINT, PLASTIC, RUBBER, STEEL, YELLOW, R, T, box, collection,  # noqa: E402
                   cyl, decals, frame, greebles, lights, panels, pipes, prism, reset, rigid, rod, save, walkways)

HALF = 6.25              # half the block's width
H = 3.75                 # half its height
FLOOR = -3.55            # top of the floor slab
POST = 0.5               # corner posts
POST_C = HALF - POST / 2              # 6.0
OUT_PLATE = 6.12         # back of the outside wall plates (they stand 6 cm out from it)
IN_PLATE = 5.85          # back of the inside wall plates (6 cm inward)
WALL_TOP = 3.15          # top of the outside wall plates; the fascia beams above
CEIL = 2.95              # back of the ceiling plates (they hang 6 cm down)
DECK_UNDER = 2.97
DECK_TOP = 3.65          # the tower plate and the fans stand on it, up to the block's top (H)
MID_C = 3.55             # in line with the tower's columns (segment.py)
DOOR_W = 2.2             # doorway, centred in the Front face
DOOR_TOP = -0.95
RAMP_Y = -5.6            # the ramp from the block's front edge up to the floor
TANK_X = 3.55
TANK_Y = 3.55
TANK_R = 1.7
TANK_TOP = 1.5           # top of the shell; the roof cone above
RISER_X = 0.7            # as segment.py
RISER_Y = 3.2
RISER_R = 0.14
TURB_Y = 0.0
TURB_Z = -1.85           # turbine axis height
PED_TOP = TURB_Z - 1.05
COL_X = -1.0             # the steam generator column, over the low-pressure casing
COL_R = 0.8
BEAM_C = 2.6             # ceiling beams
FAN_C = 4.95             # roof fans, in the corner squares outside the tower's footprint
LOD1_DIST = 20           # LOD0 is the inside, seen from within the room (corners about 8.5 m from the centre)
LOD2_DIST = 100
SIDES = ((1, 1), (1, -1), (-1, 1), (-1, -1))
# Wall frames, panel convention (local +Z = the way the face looks, local +Y = up), keyed by the face
FACES = {"front": (0, -1), "back": (0, 1), "left": (1, 0), "right": (-1, 0)}


def outward(face, d, z=0.0):
    """Frame on the plane d metres out from the centre on `face`, looking out of the block."""
    nx, ny = FACES[face]
    return frame((nx * d, ny * d, z), (nx, ny, 0), y=(0, 0, 1))


def inward(face, d, z=0.0):
    """Frame on the plane d metres out from the centre on `face`, looking into the room."""
    nx, ny = FACES[face]
    return frame((nx * d, ny * d, z), (-nx, -ny, 0), y=(0, 0, 1))


# ---------------------------------------------------------------- shell

def slab(c, lod):
    """The floor slab, cut at the doorway for the ramp."""
    b = 0.03 if lod == 0 else 0
    box(c, "Slab", (2 * HALF - 0.4, HALF - RAMP_Y - 0.2, FLOOR + H), (0, (RAMP_Y + HALF - 0.2) / 2, (FLOOR - H) / 2),
        DARKER, bevel=b)
    for i, s in enumerate((1, -1)):
        w = HALF - 0.2 - DOOR_W / 2
        box(c, f"SlabFront{i}", (w, HALF - 0.2 + RAMP_Y, FLOOR + H),
            (s * (DOOR_W / 2 + w / 2), (RAMP_Y - HALF + 0.2) / 2, (FLOOR - H) / 2), DARKER, bevel=b)
    ramp(c, lod)


def ramp(c, lod):
    """A wedge across the doorway from the block's bottom edge up to the floor."""
    outline = [(-HALF, -H), (RAMP_Y, -H), (RAMP_Y, FLOOR), (-HALF, -H + 0.03)]
    m = frame((-DOOR_W / 2, 0, 0), (1, 0, 0), y=(0, 0, 1))     # local X = world Y, local Y = world Z
    o = prism(c, "Ramp", outline, DOOR_W, DARKER, bevel=0.01 if lod == 0 else 0, m=m)
    if lod == 0:
        rise, run = FLOOR + H - 0.03, HALF + RAMP_Y
        for k in range(3):
            # Yellow anti-slip strips across it
            t = 0.2 + 0.3 * k
            at = (0, -HALF + t * run, -H + 0.03 + t * rise)
            box(c, f"RampStrip{k}", (DOOR_W - 0.2, 0.06, 0.012), (0, 0, 0.004), YELLOW,
                m=frame(at, (0, -rise, run), y=(0, run, rise)))
    return o


def posts(c, lod, height=None):
    top = H if height is None else -H + height
    for i, (sx, sy) in enumerate(SIDES):
        x, y = sx * POST_C, sy * POST_C
        if lod == 0:
            panels.beam(c, f"Post{i}", (x, y, -H), (x, y, top), size=POST)
        else:
            box(c, f"Post{i}", (POST, POST, top + H), (x, y, (top - H) / 2), PAINT)


def plinth(c, lod):
    """A dark band round the outside at the foot of the walls, broken at the doorway."""
    t, z0, z1 = 0.22, -H, -3.4
    for face in FACES:
        nx, ny = FACES[face]
        spans = [(-POST_C + POST / 2, -DOOR_W / 2 - 0.25), (DOOR_W / 2 + 0.25, POST_C - POST / 2)] \
            if face == "front" else [(-POST_C + POST / 2, POST_C - POST / 2)]
        for k, (u0, u1) in enumerate(spans):
            u = (u0 + u1) / 2
            loc = (u if nx == 0 else nx * (HALF - 0.03 - t / 2), u if ny == 0 else ny * (HALF - 0.03 - t / 2),
                   (z0 + z1) / 2)
            size = (u1 - u0 if nx == 0 else t, u1 - u0 if ny == 0 else t, z1 - z0)
            box(c, f"Plinth{face}{k}", size, loc, DARKER, bevel=0.02 if lod == 0 else 0)


def fascia(c, lod):
    """Beams along the roof's edges between the posts."""
    z = (WALL_TOP + DECK_TOP) / 2
    size = DECK_TOP - WALL_TOP
    for i, (x, y, ax) in enumerate(((0, POST_C, "x"), (0, -POST_C, "x"), (POST_C, 0, "y"), (-POST_C, 0, "y"))):
        a = (-POST_C + POST / 2, y, z) if ax == "x" else (x, -POST_C + POST / 2, z)
        b = (POST_C - POST / 2, y, z) if ax == "x" else (x, POST_C - POST / 2, z)
        if lod == 0:
            panels.beam(c, f"Fascia{i}", a, b, size=size, up=(0, 0, 1))
        else:
            box(c, f"Fascia{i}", (abs(b[0] - a[0]) or size, abs(b[1] - a[1]) or size, size),
                ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), PAINT)


def outer_walls(c, lod):
    """The outside: panel grids between the posts, the doorway frame, vents, hatches, decals."""
    z0, z1 = -3.4, WALL_TOP
    w = 2 * (POST_C - POST / 2) - 0.02
    if lod == 2:
        for face in ("back", "left", "right"):
            box(c, f"Wall{face}", (w, 0.12, z1 - z0), (0, 0, 0), PAINT, m=outward(face, OUT_PLATE - 0.06,
                                                                                    (z0 + z1) / 2) @ R(math.pi / 2, "X"))
        for k, (u0, u1, a, b) in enumerate(_front_pieces(z0, z1)):
            box(c, f"Wallfront{k}", (u1 - u0, 0.12, b - a), ((u0 + u1) / 2, 0, 0), PAINT,
                m=outward("front", OUT_PLATE - 0.06, (a + b) / 2) @ R(math.pi / 2, "X"))
        # The doorway seen from far: a dark recess
        box(c, "DoorDark", (DOOR_W, 0.1, DOOR_TOP - FLOOR), (0, -5.2, (DOOR_TOP + FLOOR) / 2), DARKER)
        return
    cols = 4 if lod == 0 else 2
    for face in ("back", "left", "right"):
        panels.panel_grid(c, f"Wall{face}", w, z1 - z0, cols, 3, t=0.06, m=outward(face, OUT_PLATE, (z0 + z1) / 2))
    for k, (u0, u1, a, b) in enumerate(_front_pieces(z0, z1)):
        n = max(1, round((u1 - u0) / 2.9)) if lod == 0 else 1
        rows = max(1, round((b - a) / 2.2)) if lod == 0 else 1
        panels.panel_grid(c, f"Wallfront{k}", u1 - u0, b - a, n, rows, t=0.06,
                          m=outward("front", OUT_PLATE, (a + b) / 2) @ T(-(u0 + u1) / 2))
    door_frame(c, lod)
    if lod == 1:
        return
    # Vents high up on the sides (the room's air), hatches low, signs and seams
    for face in ("left", "right", "back"):
        f = outward(face, OUT_PLATE + 0.06)
        for k, u in enumerate((-3.0, 3.0)):
            greebles.vent(c, f"Vent{face}{k}", 1.8, 0.7, m=f @ T(u, 2.2))
        decals.band(c, f"Seam{face}", "weld", w - 0.1, 0.06, m=f @ T(0, -1.2, 0.002))
        decals.band(c, f"Rivets{face}", "rivets_a", w - 0.1, 0.04, m=f @ T(0, 0.98, 0.002))
    for face, u in (("left", -1.4), ("right", 1.4)):
        f = outward(face, OUT_PLATE + 0.06) @ T(u, -2.3)
        panels.inset_panel(c, f"Hatch{face}", 1.1, 1.7, t=0.05, mat=YELLOW, inner=PAINT, m=f)
        decals.decal(c, f"HatchHandle{face}", "hatch_handle", width=0.3, m=f @ T(0.3, 0, 0.03))
    for face in ("left", "right"):
        f = outward(face, OUT_PLATE + 0.06)
        decals.decal(c, f"Danger{face}", "danger_high_voltage", width=0.9, m=f @ T(1.4 if face == "left" else -1.4, -1.6))
        decals.decal(c, f"Gauge{face}", "plate_6_bolts", width=0.5, m=f @ T(-3.6 if face == "left" else 3.6, -2.6))
    f = outward("back", OUT_PLATE + 0.06)
    greebles.vent(c, "VentBackLow", 2.4, 0.8, m=f @ T(0, -2.4))
    decals.decal(c, "BackPlate", "vent_panel", height=1.0, m=f @ T(-3.0, -2.2))
    decals.decal(c, "BackPlate2", "vent_panel", height=1.0, m=f @ T(3.0, -2.2))
    # Front: vents either side of the door up high, a sign and sockets beside it
    f = outward("front", OUT_PLATE + 0.06)
    for k, u in enumerate((-3.6, 3.6)):
        greebles.vent(c, f"VentFront{k}", 1.8, 0.7, m=f @ T(u, 2.2))
        decals.decal(c, f"FrontSign{k}", "hazard_electric", width=0.6, m=f @ T(u * 0.55, -2.0))
    decals.decal(c, "FrontSocket", "socket_large", width=0.35, m=f @ T(-1.85, -2.7))
    decals.decal(c, "FrontControl", "control_box", height=0.45, mat="Atlas3_Colorable", m=f @ T(1.85, -2.85))
    decals.band(c, "SeamFront", "weld", w - 0.1, 0.06, m=f @ T(0, 0.98, 0.002))


def _front_pieces(z0, z1):
    """(u0, u1, z0, z1) of the Front wall's panel sections round the doorway, u along the face's local X."""
    e = POST_C - POST / 2 - 0.01
    j = DOOR_W / 2 + 0.25
    return [(-e, -j, z0, z1), (j, e, z0, z1), (-j, j, DOOR_TOP + 0.25, z1)]


def door_frame(c, lod):
    """Jambs and a lintel lining the doorway through the wall, yellow outside, with chevrons and a lamp."""
    y0, y1 = -HALF + 0.04, -IN_PLATE + 0.13          # outer and inner faces of the lining
    yc, d = (y0 + y1) / 2, y1 - y0
    b = 0.015 if lod == 0 else 0
    for i, s in enumerate((1, -1)):
        box(c, f"Jamb{i}", (0.25, d, DOOR_TOP + 0.25 - FLOOR), (s * (DOOR_W / 2 + 0.125), yc, (DOOR_TOP + 0.25 + FLOOR) / 2),
            YELLOW, bevel=b)
    box(c, "Lintel", (DOOR_W, d, 0.25), (0, yc, DOOR_TOP + 0.125), YELLOW, bevel=b)
    if lod:
        return
    f = frame((0, y0, 0), (0, -1, 0), y=(0, 0, 1))
    for i, s in enumerate((1, -1)):
        for k in range(3):
            decals.decal(c, f"DoorChevron{i}{k}", "chevron_2", width=0.18, mat="PanelingDarker",
                         m=f @ T(s * (DOOR_W / 2 + 0.125), FLOOR + 0.5 + k * 0.6))
    lights.strip(c, "DoorLamp", 1.6, 0.05, mat=GLOW, m=f @ T(0, DOOR_TOP + 0.125))


def roof(c, lod):
    """The deck plate inside the fascia, the tower's plate, fans in the corners."""
    e = POST_C - POST / 2
    box(c, "Deck", (2 * e, 2 * e, DECK_TOP - DECK_UNDER), (0, 0, (DECK_UNDER + DECK_TOP) / 2), DARKER)
    # The tower's footprint: a raised plate the segments stand on (the block's top, so no face lies on another)
    box(c, "TowerPlate", (2 * MID_C + 0.4, 2 * MID_C + 0.4, H - DECK_TOP), (0, 0, (DECK_TOP + H) / 2), PAINT,
        bevel=0.02 if lod == 0 else 0)
    if lod < 2:
        for i, (sx, sy) in enumerate(SIDES):
            fan(c, f"Fan{i}", sx * FAN_C, sy * FAN_C, lod)
    if lod == 0:
        for i, (sx, sy) in enumerate(SIDES):
            decals.decal(c, f"DeckMark{i}", "chevron_3", width=0.3, mat="PanelingDarker",
                         m=T(sx * (MID_C + 0.45), sy * (MID_C + 0.45), DECK_TOP) @ R(math.atan2(sy, sx) + math.pi / 2))


def fan(c, name, x, y, lod):
    """An air-cooled condenser cell on the deck: a dark opening, a shroud ring, hub and blades, a grille on top."""
    z = DECK_TOP
    cyl(c, name + "Opening", 1.0, 0.01, (x, y, z + 0.005), mat=DARKER, segs=24 if lod == 0 else 12)
    cyl(c, name + "Hub", 0.2, 0.06, (x, y, z + 0.04), mat=STEEL, segs=12)
    if lod == 0:
        for k in range(8):
            # The shroud: eight plates in a ring round the opening
            a = k * math.pi / 4
            box(c, f"{name}Shroud{k}", (0.06, 0.82, H - z - 0.01), (1.03, 0, (z + H) / 2 - 0.005), DARK,
                matrix=Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z"))
        for k in range(5):
            # Pitched about its own long axis, then turned into place round the hub
            m = (Matrix.Translation((x, y, z + 0.04)) @ Matrix.Rotation(k * 2 * math.pi / 5, 4, "Z")
                 @ Matrix.Translation((0.55, 0, 0)) @ Matrix.Rotation(0.3, 4, "X"))
            box(c, f"{name}Blade{k}", (0.75, 0.16, 0.02), (0, 0, 0), STEEL, matrix=m)
        for k in range(3):
            box(c, f"{name}Bar{k}", (2.0, 0.04, 0.03), (0, (k - 1) * 0.5, H - 0.015), DARK,
                matrix=Matrix.Translation((x, y, 0)))


# ---------------------------------------------------------------- the room's surfaces

def inner_walls(c):
    """Panel grids on the inside of the walls, a kick plate at their foot, trims in the corners."""
    z0, z1 = -3.25, CEIL - 0.08
    e = IN_PLATE - 0.13
    for face in ("back", "left", "right"):
        panels.panel_grid(c, f"In{face}", 2 * e, z1 - z0, 4, 3, t=0.06, mat=PAINT, m=inward(face, IN_PLATE, (z0 + z1) / 2))
        box(c, f"Kick{face}", (2 * e, 0.12, 0.3), (0, 0, 0), DARKER, bevel=0.01,
            m=inward(face, IN_PLATE - 0.06, FLOOR + 0.15) @ R(math.pi / 2, "X"))
    j = DOOR_W / 2 + 0.25
    for k, (u0, u1, a, b) in enumerate([(-e, -j, z0, z1), (j, e, z0, z1), (-j, j, DOOR_TOP + 0.25, z1)]):
        panels.panel_grid(c, f"Infront{k}", u1 - u0, b - a, max(1, round((u1 - u0) / 2.9)), max(1, round((b - a) / 2.0)),
                          t=0.06, m=inward("front", IN_PLATE, (a + b) / 2) @ T((u0 + u1) / 2))
        if k < 2:
            box(c, f"Kickfront{k}", (u1 - u0, 0.12, 0.3), ((u0 + u1) / 2, 0, 0), DARKER, bevel=0.01,
                m=inward("front", IN_PLATE - 0.06, FLOOR + 0.15) @ R(math.pi / 2, "X"))
    for i, (sx, sy) in enumerate(SIDES):
        x, y = sx * (IN_PLATE - 0.16), sy * (IN_PLATE - 0.16)
        panels.beam(c, f"InCorner{i}", (x, y, FLOOR), (x, y, CEIL), size=0.26, groove=False, mat=DARKER)


def ceiling(c, lod):
    """Ceiling plates, a square of beams round the column, light strips between them."""
    e = IN_PLATE - 0.03
    panels.panel_grid(c, "Ceiling", 2 * e, 2 * e, 5, 5, t=0.06, chamfer=0.05, mat=PAINT,
                      m=frame((0, 0, CEIL), (0, 0, -1), y=(0, 1, 0)))
    z = CEIL - 0.06 - 0.15
    for s in (1, -1):
        panels.beam(c, f"CeilBeamX{s}", (-e + 0.2, s * BEAM_C, z), (e - 0.2, s * BEAM_C, z), size=0.3, up=(0, 0, 1))
        panels.beam(c, f"CeilBeamY{s}", (s * BEAM_C, -e + 0.2, z - 0.0), (s * BEAM_C, -BEAM_C - 0.15, z), size=0.3,
                    up=(0, 0, 1))
        panels.beam(c, f"CeilBeamYb{s}", (s * BEAM_C, -BEAM_C + 0.15, z), (s * BEAM_C, BEAM_C - 0.15, z), size=0.3,
                    up=(0, 0, 1))
        panels.beam(c, f"CeilBeamYc{s}", (s * BEAM_C, BEAM_C + 0.15, z), (s * BEAM_C, e - 0.2, z), size=0.3,
                    up=(0, 0, 1))
    if lod:
        return
    under = frame((0, 0, CEIL - 0.06), (0, 0, -1), y=(0, 1, 0))
    k = 0
    for x in (-4.2, 0.0, 4.2):
        for y in (-4.2, 0.0, 4.2):
            if (x, y) == (0.0, 0.0):
                continue
            # under.frame: local X = world -X, local Y = world Y
            lights.strip(c, f"CeilLight{k}", 1.6, 0.08, mat=GLOW, m=under @ T(-x, y))
            k += 1


def floor_marks(c):
    """Yellow lines round the turbine pedestal and a walkway from the door."""
    z = FLOOR + 0.006
    x0, x1, y0, y1 = -4.7, 4.7, TURB_Y - 1.6, TURB_Y + 1.6
    t = 0.08
    # Long sides between the short ones, the walkway up to the near side: no two lines overlap
    for i, y in enumerate((y0, y1)):
        box(c, f"FloorLine{i}", (x1 - x0 - t, t, 0.012), (0, y, z), YELLOW)
    for i, x in enumerate((x0, x1)):
        box(c, f"FloorLineEnd{i}", (t, y1 - y0 + t, 0.012), (x, 0, z), YELLOW)
    for i, s in enumerate((1, -1)):
        a, b = RAMP_Y + 0.3, y0 - t / 2
        box(c, f"Walkway{i}", (t, b - a, 0.012), (s * (DOOR_W / 2 - 0.1), (a + b) / 2, z), YELLOW)


# ---------------------------------------------------------------- machinery

def tanks(c, lod, height=None):
    """The hot tank (Left, bare insulation cladding) and the cold tank (Right, painted) against the back wall."""
    top = TANK_TOP if height is None else FLOOR + height
    segs = (40, 20, 12)[lod]
    for i, (sx, mat) in enumerate(((1, STEEL), (-1, PAINT))):
        x = sx * TANK_X
        cyl(c, f"TankFooting{i}", TANK_R + 0.12, 0.2, (x, TANK_Y, FLOOR + 0.1), mat=DARK, segs=segs,
            bevel=0.02 if lod == 0 else 0)
        cyl(c, f"Tank{i}", TANK_R, top - FLOOR - 0.2, (x, TANK_Y, (top + FLOOR + 0.2) / 2), mat=mat, segs=segs)
        if height is not None:
            continue
        cyl(c, f"TankRoof{i}", TANK_R, 0.5, (x, TANK_Y, top + 0.25), mat=mat, segs=segs, r2=0.5)
        if lod == 2:
            continue
        cyl(c, f"TankNozzle{i}", 0.32, 0.3, (x, TANK_Y, top + 0.6), mat=DARK, segs=16, bevel=0.02 if lod == 0 else 0)
        if lod == 1:
            continue
        for k, z in enumerate((-2.4, -0.9, 0.6)):
            cyl(c, f"TankBand{i}{k}", TANK_R + 0.04, 0.1, (x, TANK_Y, z), mat=DARK, segs=segs, bevel=0.01)
        greebles.fins_radial(c, f"TankFins{i}", TANK_R - 0.02, TANK_R + 0.1, 0.35, 32, m=T(x, TANK_Y, FLOOR + 0.2))
        # Ladder up the side that faces the room, a gauge and a sign wrapped on the shell
        ly = TANK_Y - math.sqrt(TANK_R ** 2 - 0.9 ** 2) - 0.14
        walkways.ladder(c, f"TankLadder{i}", (x + sx * 0.9, ly, FLOOR + 0.2), (x + sx * 0.9, ly, top + 0.15),
                        wall=(0, 1, 0))
        decals.decal_on_cylinder(c, f"TankSign{i}", "hazard_electric" if sx > 0 else "plate_6_bolts", TANK_R,
                                 -math.pi / 2 + sx * 0.25, -1.6, 0.5, m=T(x, TANK_Y, 0))
        decals.decal_on_cylinder(c, f"TankGauge{i}", "gauge", TANK_R, -math.pi / 2 - sx * 0.35, -0.2, 0.35,
                                 m=T(x, TANK_Y, 0))


def risers(c, lod):
    """The tower's risers down through the ceiling and over into their tanks' roofs."""
    segs = 16 if lod == 0 else 8
    z = 2.3
    for i, sx in enumerate((1, -1)):
        pts = [(sx * RISER_X, RISER_Y, CEIL - 0.02), (sx * RISER_X, RISER_Y, z), (sx * 2.55, RISER_Y, z),
               (sx * 2.55, RISER_Y, 1.72)]
        pipes.pipe(c, f"Riser{i}", pts, RISER_R, PAINT, bend_r=0.35, segs=segs)
        if lod == 0:
            pipes.collar(c, f"RiserCollar{i}", (sx * RISER_X, RISER_Y, CEIL - 0.15), (0, 0, 1), RISER_R)
            pipes.flange(c, f"RiserFlange{i}", (sx * 1.6, RISER_Y, z), (1, 0, 0), RISER_R)
            pipes.band(c, f"RiserBand{i}", (sx * 2.55, RISER_Y, 1.95), (0, 0, 1), RISER_R,
                       mat=YELLOW if sx > 0 else "PaintedMetal_Colorable")


def turbine(c, lod):
    """Pedestal, high- and low-pressure casings, generator with cooling ribs, exciter, along X."""
    segs = (32, 16, 8)[lod]
    box(c, "Pedestal", (8.8, 2.6, PED_TOP - FLOOR), (0, TURB_Y, (FLOOR + PED_TOP) / 2), DARK,
        bevel=0.04 if lod == 0 else 0)
    b = 0.03 if lod == 0 else 0
    # High pressure (Right, -X) widening into low pressure
    cyl(c, "HPCasing", 0.65, 2.0, (-3.2, TURB_Y, TURB_Z), axis="X", mat=PAINT, segs=segs, r2=0.95, bevel=b)
    cyl(c, "LPCasing", 1.15, 2.4, (-1.0, TURB_Y, TURB_Z), axis="X", mat=PAINT, segs=segs, bevel=b)
    cyl(c, "Generator", 1.0, 2.6, (2.0, TURB_Y, TURB_Z), axis="X", mat=PAINT, segs=segs, bevel=b)
    cyl(c, "Exciter", 0.5, 0.8, (3.8, TURB_Y, TURB_Z), axis="X", mat=DARK, segs=segs, bevel=b)
    if lod == 2:
        return
    cyl(c, "Shaft", 0.18, 8.8, (0, TURB_Y, TURB_Z), axis="X", mat=STEEL, segs=16)
    for k, x in enumerate((-4.3, 0.4, 4.3)):
        box(c, f"Bearing{k}", (0.35, 0.8, TURB_Z - PED_TOP), (x, TURB_Y, (TURB_Z + PED_TOP) / 2), DARK, bevel=b)
    if lod == 1:
        return
    for k, x in enumerate((0.9, 1.15, 1.4, 2.6, 2.85, 3.1)):
        cyl(c, f"Rib{k}", 1.06, 0.1, (x, TURB_Y, TURB_Z), axis="X", mat=DARK, segs=segs, bevel=0.01)
    greebles.fins_radial(c, "ExciterFins", 0.48, 0.62, 0.6, 24, m=T(3.5, TURB_Y, TURB_Z) @ R(math.pi / 2, "Y"))
    # Split line flanges on the casings, with bolts
    box(c, "HPFlange", (1.96, 2.0, 0.08), (-3.2, TURB_Y, TURB_Z), DARK, bevel=0.01)
    box(c, "LPFlange", (2.2, 2.42, 0.08), (-1.0, TURB_Y, TURB_Z), DARK, bevel=0.01)
    for s in (1, -1):
        greebles.bolt_row(c, f"LPBolts{s}", 2.2, 10, r=0.02, m=T(-1.0, TURB_Y + s * 1.17, TURB_Z + 0.04))
    for k, x in enumerate((-2.2, 0.2)):
        cyl(c, f"CasingRim{k}", 1.2, 0.1, (x + (0.06 if k == 0 else -0.06), TURB_Y, TURB_Z), axis="X", mat=DARKER,
            segs=segs, bevel=0.01)
    decals.decal_on_cylinder(c, "GenSign", "danger_high_voltage", 1.0, -math.pi / 2, 0, 0.55,
                             m=T(2.0, TURB_Y, TURB_Z) @ R(math.pi / 2, "Y"))
    decals.decal_on_cylinder(c, "LPHatch", "hatch_square", 1.15, -math.pi / 2 - 0.5, 0.5, 0.5,
                             m=T(-1.0, TURB_Y, TURB_Z) @ R(math.pi / 2, "Y"))
    # Terminal box on the generator, cables down to the floor, a railing on the front of the pedestal
    box(c, "TermBox", (0.7, 0.5, 0.45), (2.0, TURB_Y + 0.75, TURB_Z + 0.75), DARKER, bevel=0.02)
    for k in range(3):
        pipes.hose(c, f"Cable{k}", [(1.8 + k * 0.2, TURB_Y + 0.95, TURB_Z + 0.7), (1.8 + k * 0.2, TURB_Y + 1.25, TURB_Z),
                                    (1.7 + k * 0.25, TURB_Y + 1.42, PED_TOP - 0.2), (1.6 + k * 0.3, TURB_Y + 1.55, FLOOR + 0.03)],
                   0.035, mat=RUBBER)
    greebles.bolt_row(c, "PedBolts", 8.4, 24, r=0.02, m=T(0, TURB_Y - 1.3, PED_TOP - 0.06) @ R(math.pi / 2, "X"))
    decals.band(c, "PedStripe", "line_b", 8.6, 0.08, mat="PanelingDarker",
                m=T(0, TURB_Y - 1.3, PED_TOP - 0.2) @ R(math.pi / 2, "X"))


def column(c, lod):
    """The steam generator: a vertical shell hanging from a ceiling mount, its foot on the low-pressure casing."""
    segs = (32, 16, 10)[lod]
    x, y = COL_X, TURB_Y
    b = 0.03 if lod == 0 else 0
    cyl(c, "ColFoot", 0.5, 0.6, (x, y, -0.55), mat=DARK, segs=segs, r2=COL_R, bevel=b)
    cyl(c, "ColShell", COL_R, 2.6, (x, y, 1.05), mat=PAINT, segs=segs, bevel=b)
    cyl(c, "ColTop", COL_R, 0.32, (x, y, 2.51), mat=DARK, segs=segs, r2=0.55, bevel=b)
    box(c, "ColMount", (1.9, 1.9, 0.22), (x, y, CEIL - 0.06 - 0.12), DARKER, bevel=b)
    if lod == 2:
        return
    for k, z in enumerate((-0.2, 0.9, 2.3)):
        cyl(c, f"ColBand{k}", COL_R + 0.05, 0.12, (x, y, z), mat=DARKER, segs=segs, bevel=0.01 if lod == 0 else 0)
    if lod == 1:
        return
    for k in range(4):
        # Hangers from the mount down to the top band
        a = math.pi / 4 + k * math.pi / 2
        rod(c, f"ColHanger{k}", (x + 0.85 * math.cos(a), y + 0.85 * math.sin(a), CEIL - 0.3),
            (x + (COL_R + 0.03) * math.cos(a), y + (COL_R + 0.03) * math.sin(a), 2.36), 0.04, STEEL, segs=8)
    greebles.bolts(c, "ColMountBolts", [(x + sx * 0.8, y + sy * 0.8) for sx, sy in SIDES], r=0.03,
                   m=T(0, 0, CEIL - 0.06 - 0.23) @ R(math.pi, "X"))
    decals.decal_on_cylinder(c, "ColHatch", "hatch_square", COL_R, -math.pi / 2, 0.35, 0.6, m=T(x, y, 0))
    decals.decal_on_cylinder(c, "ColGauge", "gauge", COL_R, -math.pi / 2 + 0.7, 1.5, 0.3, m=T(x, y, 0))
    decals.decal_on_cylinder(c, "ColPlate", "plate_4_bolts", COL_R, -math.pi / 2 - 0.7, 1.5, 0.25, m=T(x, y, 0))


def salt_pipes(c, lod):
    """Hot salt from the hot tank over to the column's top, cold salt from its foot back to the cold tank, steam
    from the column down into the high-pressure casing."""
    s = 16 if lod == 0 else 8
    hot = [(TANK_X, TANK_Y, 1.9), (TANK_X, TANK_Y, 2.3), (TANK_X, TURB_Y, 2.3), (COL_X + 1.2, TURB_Y, 2.3),
           (COL_X + 1.2, TURB_Y, 1.9), (COL_X + COL_R - 0.05, TURB_Y, 1.9)]
    pipes.pipe(c, "HotSalt", hot, 0.12, STEEL, bend_r=0.3, segs=s)
    cold = [(COL_X - COL_R + 0.05, TURB_Y, 0.0), (-2.6, TURB_Y, 0.0), (-2.6, 2.3, 0.0)]
    pipes.pipe(c, "ColdSalt", cold, 0.12, PAINT, bend_r=0.3, segs=s)
    steam = [(-1.5, TURB_Y - 0.45, -0.5), (-2.8, TURB_Y - 0.45, -0.5), (-2.8, TURB_Y - 0.45, -1.2)]
    pipes.pipe(c, "Steam", steam, 0.1, STEEL, bend_r=0.25, segs=s)
    if lod:
        return
    pipes.flange(c, "HotFlange0", (TANK_X, 1.6, 2.3), (0, 1, 0), 0.12)
    pipes.flange(c, "HotFlange1", (COL_X + 1.2, TURB_Y, 2.05), (0, 0, 1), 0.12)
    pipes.valve(c, "HotValve", (1.2, TURB_Y, 2.3), (1, 0, 0), 0.12, up=(0, -1, 0))
    pipes.band(c, "HotBand", (TANK_X, 0.8, 2.3), (0, 1, 0), 0.12, mat=YELLOW)
    pipes.flange(c, "ColdFlange", (-2.6, 1.0, 0.0), (0, 1, 0), 0.12)
    pipes.band(c, "ColdBand", (-2.6, 0.5, 0.0), (0, 1, 0), 0.12, mat="PaintedMetal_Colorable")
    pipes.flange(c, "SteamFlange", (-2.2, TURB_Y - 0.45, -0.5), (1, 0, 0), 0.1)
    for k, (x, y) in enumerate(((TANK_X, 1.0), (2.0, TURB_Y))):
        pipes.clamp(c, f"HotHanger{k}", (x, y, 2.3), (0, 1, 0) if k == 0 else (1, 0, 0), 0.12,
                    (0, 0, CEIL - 0.06 - 2.3))


def service_lines(c, lod):
    """Thin pipes and a cable tray along the ceiling at the front and down the Right wall to the manifold."""
    z = 2.45
    e = IN_PLATE - 0.07
    for k, (dx, r, mat) in enumerate(((0.0, 0.07, PAINT), (0.22, 0.05, YELLOW), (0.4, 0.05, STEEL))):
        pts = [(-4.95 + dx, e, z), (-4.95 + dx, -4.95 + dx, z), (e, -4.95 + dx, z)]
        pipes.pipe(c, f"Service{k}", pts, r, mat, bend_r=0.5, segs=12 if lod == 0 else 6)
    if lod:
        return
    for k, y in enumerate((3.0, -1.0)):
        pipes.clamp(c, f"ServiceClamp{k}", (-4.95, y, z), (0, 1, 0), 0.07, (0, 0, CEIL - 0.06 - z))
    for k, x in enumerate((-1.5, 1.8)):
        pipes.clamp(c, f"ServiceClampF{k}", (x, -4.95, z), (1, 0, 0), 0.07, (0, 0, CEIL - 0.06 - z))


def cabinets(c, lod):
    """A row of control cabinets along the Left wall's front half, facing the room."""
    x = IN_PLATE - 0.06 - 0.06 - 0.31
    ys = (-4.6, -3.65, -2.7, -1.75)
    if lod:
        box(c, "Cabinets", (0.6, 3.8, 2.1), (x, -3.17, FLOOR + 1.05), DARKER)
        return
    for k, y in enumerate(ys):
        greebles.cabinet(c, f"Cabinet{k}", 0.9, 2.1, 0.6, m=T(x, y, FLOOR) @ R(-math.pi / 2))
        f = frame((x - 0.32, y, FLOOR + 1.75), (-1, 0, 0), y=(0, 0, 1))
        for j in range(3):
            lights.indicator(c, f"CabLamp{k}{j}", 0.025, mat=GLOW, m=f @ T(-0.2 + j * 0.1, 0))
    decals.decal(c, "CabSign", "danger_high_voltage", width=0.7,
                 m=frame((IN_PLATE - 0.06, -0.95, 0.5), (-1, 0, 0), y=(0, 0, 1)))


def desk(c, lod):
    """The operator's desk in front of the turbine with three screens, a chair behind it."""
    x0, y0 = 2.4, -3.6              # centre of the desk; the operator sits on its Front side, looking Back
    if lod:
        box(c, "Desk", (2.4, 0.9, 0.85), (x0, y0, FLOOR + 0.425), DARKER)
        return
    box(c, "DeskBody", (2.4, 0.8, 0.75), (x0, y0 + 0.05, FLOOR + 0.375), DARKER, bevel=0.02)
    box(c, "DeskTop", (2.5, 0.95, 0.05), (x0, y0, FLOOR + 0.775), PAINT, bevel=0.012)
    # A sloped control strip at the back of the top, three screens on stands above it
    tilt = frame((x0, y0 + 0.2, FLOOR + 0.86), (0, -0.6, 0.8), y=(0, 0.8, 0.6))
    box(c, "DeskPanel", (2.3, 0.35, 0.12), (0, 0, -0.04), DARKER, bevel=0.015, m=tilt)
    for k in range(10):
        lights.indicator(c, f"DeskLamp{k}", 0.02, mat=GLOW, m=tilt @ T(-1.0 + k * 0.22, 0.08, 0.02))
    decals.decal(c, "DeskButtons", "slot_grid", height=0.14, mat="PanelingDarker", m=tilt @ T(-0.5, -0.07, 0.022))
    decals.decal(c, "DeskButtons2", "slot_grid", height=0.14, mat="PanelingDarker", m=tilt @ T(0.5, -0.07, 0.022))
    for k, dx in enumerate((-0.8, 0.0, 0.8)):
        turn = R(-0.25 * (k - 1))
        sx, sy = x0 + dx, y0 + 0.3
        box(c, f"ScreenStand{k}", (0.08, 0.08, 0.35), (sx, sy + 0.05, FLOOR + 0.975), DARK)
        f = T(sx, sy, FLOOR + 1.35) @ turn @ frame((0, 0, 0), (0, -1, 0.15), y=(0, 0.15, 1))
        lights.screen(c, f"Screen{k}", 0.66, 0.4, mat=GLOW, m=f)
    box(c, "Keyboard", (0.5, 0.18, 0.025), (x0, y0 - 0.2, FLOOR + 0.81), PLASTIC, bevel=0.006)
    # Chair
    cx, cy = x0, y0 - 0.95
    cyl(c, "ChairBase", 0.28, 0.05, (cx, cy, FLOOR + 0.025), mat=DARK, segs=16, bevel=0.01)
    cyl(c, "ChairPost", 0.035, 0.38, (cx, cy, FLOOR + 0.24), mat=STEEL, segs=10)
    box(c, "ChairSeat", (0.5, 0.48, 0.08), (cx, cy, FLOOR + 0.47), PLASTIC, bevel=0.02)
    box(c, "ChairBack", (0.46, 0.07, 0.55), (cx, cy - 0.27, FLOOR + 0.83), PLASTIC, bevel=0.02,
        matrix=T(cx, cy - 0.27, FLOOR + 0.55) @ R(-0.12, "X") @ T(-cx, -(cy - 0.27), -(FLOOR + 0.55)))


def manifold(c, lod):
    """On the Right wall's front half: three feed lines from floor to ceiling with valves, a header across them,
    a pump on a skid, a wall panel with gauges."""
    xw = -(IN_PLATE - 0.06)             # the inside wall plates' face
    xp = xw + 0.35                      # pipe centres
    ys = (-4.2, -3.6, -3.0)
    if lod:
        box(c, "Manifold", (0.6, 1.6, CEIL - FLOOR - 0.1), (xw + 0.3, -3.6, (CEIL + FLOOR) / 2), PAINT)
        box(c, "Pump", (1.0, 1.6, 0.9), (xw + 1.4, -2.55, FLOOR + 0.45), DARK)
        return
    for k, y in enumerate(ys):
        pipes.pipe(c, f"Feed{k}", [(xp, y, FLOOR - 0.02), (xp, y, CEIL - 0.04)], 0.09, (PAINT, STEEL, YELLOW)[k], segs=12)
        pipes.flange(c, f"FeedFlangeLo{k}", (xp, y, FLOOR + 0.1), (0, 0, 1), 0.09)
        pipes.valve(c, f"FeedValve{k}", (xp, y, -1.6 + 0.25 * k), (0, 0, 1), 0.09, up=(1, 0, 0))
        for j, z in enumerate((-2.6, 0.4, 2.0)):
            pipes.clamp(c, f"FeedClamp{k}{j}", (xp, y, z), (0, 0, 1), 0.09, (xw - xp, 0, 0))
    px, py = xw + 1.4, -2.55
    pipes.pipe(c, "Header", [(xp + 0.2, -4.6, -0.6), (xp + 0.2, py + 0.45, -0.6), (px, py + 0.45, -0.6),
                             (px, py + 0.45, FLOOR + 0.85)], 0.1, DARK, bend_r=0.35, segs=12)
    for k, y in enumerate(ys):
        rod(c, f"HeaderTee{k}", (xp + 0.06, y, -0.6), (xp + 0.2, y, -0.6), 0.06, DARK, segs=10)
    # Pump skid: base, pump casing, motor with fins, a pipe from the header down into it
    box(c, "Skid", (1.1, 1.7, 0.15), (px, py, FLOOR + 0.075), YELLOW, bevel=0.02)
    cyl(c, "PumpCasing", 0.35, 0.5, (px, py + 0.45, FLOOR + 0.55), axis="Y", mat=PAINT, segs=24, bevel=0.03)
    cyl(c, "PumpMotor", 0.3, 0.8, (px, py - 0.25, FLOOR + 0.55), axis="Y", mat=DARK, segs=24, bevel=0.03)
    greebles.fins_radial(c, "PumpFins", 0.29, 0.38, 0.7, 20, m=T(px, py - 0.6, FLOOR + 0.55) @ R(-math.pi / 2, "X"))
    box(c, "PumpFoot", (0.5, 1.1, 0.2), (px, py, FLOOR + 0.25), DARKER, bevel=0.02)
    # Wall panel with gauges and lamps between the feed lines and the front wall
    f = frame((xw, -1.2, -0.3), (1, 0, 0), y=(0, 0, 1))
    panels.inset_panel(c, "GaugePanel", 1.2, 1.4, m=f)
    for k, (u, v) in enumerate(((-0.25, 0.3), (0.25, 0.3))):
        decals.decal(c, f"Gauge{k}", "gauge", width=0.35, m=f @ T(u, v, 0.08))
    for k in range(4):
        lights.indicator(c, f"PanelLamp{k}", 0.04, mat=GLOW, m=f @ T(-0.3 + k * 0.2, -0.15, 0.08))
    decals.decal(c, "PanelSwitches", "control_box", height=0.4, mat="Atlas3_Colorable", m=f @ T(0, -0.42, 0.08))


def front_wall_inside(c):
    """Either side of the doorway inside: a hatch, a vent, a floodlight over the door, signs."""
    f = inward("front", IN_PLATE - 0.06)
    greebles.hatch(c, "InHatch", 1.0, 1.6, m=f @ T(-3.5, -2.35))
    greebles.vent(c, "InVent", 1.4, 0.6, m=f @ T(3.6, 1.5))
    greebles.vent(c, "InVent2", 1.4, 0.6, m=f @ T(-3.6, 1.5))
    decals.decal(c, "InExit", "chevron_1", width=0.25, mat="PanelingDarker", m=f @ T(0, DOOR_TOP + 0.55))
    decals.decal(c, "InSign", "medical", width=0.45, m=f @ T(-2.0, -1.8))
    for k, u in enumerate((-2.2, 2.2)):
        lights.floodlight(c, f"InFlood{k}", 0.14, mat=GLOW, m=f @ T(u, 2.0) @ frame((0, 0, 0), (0, -0.5, 0.85)))
    # The back wall above the tanks: two floodlights and a vent
    b = inward("back", IN_PLATE - 0.06)
    greebles.vent(c, "BackVent", 1.6, 0.6, m=b @ T(0, 0.3))
    for k, u in enumerate((-1.2, 1.2)):
        lights.floodlight(c, f"BackFlood{k}", 0.14, mat=GLOW, m=b @ T(u, 2.0) @ frame((0, 0, 0), (0, -0.5, 0.85)))


# ---------------------------------------------------------------- collision

def hull(c, name, points):
    """A convex hull collision shape round the given points."""
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=list(bm.verts))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    c.objects.link(o)
    return rigid(o, "CONVEX_HULL")


def _corners(x0, x1, y0, y1, z0, z1):
    return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]


def collisions(c):
    """Ten shapes, Havok's limit: the floor, sloping at the front edge for the ramp; each side wall joined with what
    stands against it (cabinets on the Left, the manifold on the Right, the tanks at the back: a hull, so a sloping
    face above or beside them that no one reaches); the Front wall in three round the doorway; the roof; the
    turbine; the desk. The column, the pump and the chair have none."""
    hull(c, "ColFloor", _corners(-HALF, HALF, RAMP_Y, HALF, -H, FLOOR)
         + [(x, -HALF, z) for x in (-HALF, HALF) for z in (-H, -H + 0.03)])
    t = HALF - IN_PLATE + 0.06                       # wall thickness to the inside plates' face
    zt = CEIL - 0.06
    cab_x = IN_PLATE - 0.06 - 0.06 - 0.31
    hull(c, "ColWallLeft", _corners(HALF - t, HALF, -HALF, HALF, FLOOR, zt)
         + _corners(cab_x - 0.3, cab_x + 0.3, -5.07, -1.27, FLOOR, FLOOR + 2.1))
    xw = -(IN_PLATE - 0.06)
    hull(c, "ColWallRight", _corners(-HALF, -HALF + t, -HALF, HALF, FLOOR, zt)
         + _corners(xw, xw + 0.5, -4.4, -2.8, FLOOR, zt))
    hull(c, "ColWallBack", _corners(-HALF, HALF, HALF - t, HALF, FLOOR, zt)
         + _corners(-TANK_X - TANK_R, TANK_X + TANK_R, TANK_Y - TANK_R, HALF - t, FLOOR, TANK_TOP + 0.5))
    w = HALF - DOOR_W / 2
    for i, s in enumerate((1, -1)):
        box(c, f"ColWallFront{i}", (w, t, zt - FLOOR), (s * (DOOR_W / 2 + w / 2), -HALF + t / 2, (FLOOR + zt) / 2),
            collision=True)
    box(c, "ColLintel", (DOOR_W, t, zt - DOOR_TOP), (0, -HALF + t / 2, (zt + DOOR_TOP) / 2), collision=True)
    box(c, "ColRoof", (2 * HALF, 2 * HALF, DECK_TOP - zt), (0, 0, (DECK_TOP + zt) / 2), collision=True)
    box(c, "ColTurbine", (8.8, 2.6, TURB_Z + 1.15 - FLOOR), (0, TURB_Y, (FLOOR + TURB_Z + 1.15) / 2), collision=True)
    box(c, "ColDesk", (2.5, 0.95, 0.8), (2.4, -3.6, FLOOR + 0.4), collision=True)


# ---------------------------------------------------------------- models

def shell(c, lod):
    slab(c, lod)
    posts(c, lod)
    plinth(c, lod)
    fascia(c, lod)
    outer_walls(c, lod)
    roof(c, lod)


def interior(c, lod):
    """What is inside the room: everything at LOD0, the big shapes (seen through the doorway) at LOD1."""
    tanks(c, lod)
    turbine(c, lod)
    column(c, lod)
    cabinets(c, lod)
    desk(c, lod)
    manifold(c, lod)
    if lod == 0:
        inner_walls(c)
        ceiling(c, 0)
        floor_marks(c)
        risers(c, 0)
        salt_pipes(c, 0)
        service_lines(c, 0)
        front_wall_inside(c)
    else:
        # The inside walls and ceiling as plain surfaces, so the room is closed behind the doorway
        e = IN_PLATE - 0.13
        for face in ("back", "left", "right"):
            box(c, f"In{face}", (2 * e, 0.06, CEIL - FLOOR), (0, 0, 0), PAINT,
                m=inward(face, IN_PLATE + 0.03, (CEIL + FLOOR) / 2) @ R(math.pi / 2, "X"))
        box(c, "InCeiling", (2 * IN_PLATE, 2 * IN_PLATE, 0.06), (0, 0, CEIL - 0.03), PAINT)
        risers(c, 1)
        salt_pipes(c, 1)


def full(c, lod, m=None):
    start = len(c.objects)
    # LOD1 keeps the whole outside (it shows from 20 m, where vents and signs popping away would be seen) and
    # simplifies only the inside, of which little shows through the doorway
    shell(c, 0 if lod == 1 else lod)
    if lod < 2:
        interior(c, lod)
    if m is not None:
        for o in list(c.objects)[start:]:
            o.data.transform(m)


def block_model():
    reset()
    main = collection("Main")
    full(main, 0)
    collisions(main)
    for n, dist in ((1, LOD1_DIST), (2, LOD2_DIST)):
        full(collection(f"LOD{n}", dist), n)
    # Build stages: slab, post stubs, tank footings; posts, roof, tank shells, the pedestal; the walls, the
    # machinery's big shapes, no finishing (panels inside, lights, pipes, furniture, decals)
    bs1 = collection("BS1")
    slab(bs1, 1)
    posts(bs1, 1, height=1.2)
    tanks(bs1, 1, height=0.5)
    bs2 = collection("BS2")
    slab(bs2, 1)
    posts(bs2, 1)
    fascia(bs2, 1)
    roof(bs2, 2)
    tanks(bs2, 1)
    box(bs2, "Pedestal", (8.8, 2.6, PED_TOP - FLOOR), (0, TURB_Y, (FLOOR + PED_TOP) / 2), DARK)
    bs3 = collection("BS3")
    shell(bs3, 1)
    tanks(bs3, 1)
    turbine(bs3, 1)
    column(bs3, 1)
    for n in (1, 2, 3):
        c = collection(f"BS{n} LOD1", LOD1_DIST * 2)
        slab(c, 2)
        posts(c, 2, height=1.2 if n == 1 else None)
        if n > 1:
            fascia(c, 2)
            roof(c, 2)
        if n == 3:
            outer_walls(c, 2)
    # No MountPoints collection: the definition keeps its mountpoints, written by hand.
    save("QST_LG_TowerBase")


def preview(name, turn=0.0, segments=0, lod=0):
    """The finished base (with a tower on it when segments > 0), spun about Up, for review renders with the icon
    camera. Never built as a block."""
    reset()
    main = collection("Main")
    t = Matrix.Rotation(turn, 4, "Z")
    full(main, lod, m=t)
    if segments:
        import receiver
        import segment
        for k in range(segments):
            part = collection("Part")
            segment.full(part, 0)
            _move(part, main, t @ Matrix.Translation((0, 0, H + segment.H + 2 * segment.H * k)))
        part = collection("Part")
        receiver.full(part, 0)
        _move(part, main, t @ Matrix.Translation((0, 0, H + 2 * segment.H * segments - receiver.FLOOR)))
    save(name)


def _move(part, main, m):
    for o in list(part.objects):
        o.data.transform(m)
        main.objects.link(o)
        part.objects.unlink(o)


if __name__ == "__main__":
    block_model()
    preview("QST_LG_TowerBase_PreviewBack", turn=math.radians(180))
    preview("QST_LG_TowerBase_PreviewFar", lod=2)
    preview("QST_LG_TowerBase_PreviewTower", segments=3)
    print(__doc__[__doc__.index("Build (from"):])
