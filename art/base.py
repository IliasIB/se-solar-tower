"""Tower base model (phase 4): the power block under the tower, with LODs and build stages.

Run headless; writes .blend files into art/models/:

    blender -b --factory-startup --python art/base.py

Axes as tools/mwm_build.py reads them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up; the block (5x3x5
large cells, 12.5 x 12.5 x 7.5 m) is centred on the origin, so its floor is at z = -3.75 and its roof at 3.75.

What it holds, like the power block of a molten-salt plant (Gemasolar, Crescent Dunes): a hot and a cold salt tank at
the back, a steam generator (evaporator and superheater shells) in the middle, a steam turbine and generator on a
pedestal at the front. A steel frame carries a roof deck that the tower segments stand on; the tower's two risers
(segment.py) come down through the roof into the tanks. Air-cooled condenser fans sit flush in the roof's corners.
The front and back are open so the machinery shows; the sides have X braces.

Build (from the repo root):

    O=QuasarSolarTowers/Content/Models/QST
    python3 tools/mwm_build.py art/models/QST_LG_TowerBase.blend --out $O \\
        --icon QuasarSolarTowers/Content/Textures/GUI/Icons/QST_LG_TowerBase.dds
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_parts import DARK, DARKER, PAINT, STEEL, box, collection, cyl, reset, rod, save  # noqa: E402

HALF = 6.25              # half the block's width
H = 3.75                 # half its height
SLAB_TOP = -3.35
ROOF_UNDER = 3.15        # underside of the roof beams
DECK_UNDER = 3.45        # underside of the roof plate
DECK_TOP = 3.65          # its top; the tower plate and the fans stand on it, up to the block's top (H)
COLUMN = 0.5
CORNER_C = HALF - COLUMN / 2          # 6.0
MID_C = 3.55                          # in line with the tower's columns (segment.py)
TANK_X = 3.3
TANK_Y = 2.8
TANK_R = 2.3
TANK_TOP = 1.9                        # top of the shell; the roof cone above
RISER_X = 0.7                         # as segment.py
RISER_Y = 3.2
RISER_R = 0.14
TURB_Y = -3.6
TURB_Z = -1.4                         # turbine axis height
SG_Y = -0.9                           # steam generator shells
FAN_C = 4.95                          # roof fans, in the corner squares outside the tower's footprint
LOD1_DIST = 50
LOD2_DIST = 150
SIDES = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def column_spots():
    """(x, y) of every frame column: four corners and two per face in line with the tower's columns."""
    spots = [(sx * CORNER_C, sy * CORNER_C) for sx, sy in SIDES]
    for s in (1, -1):
        for t in (1, -1):
            spots += [(s * MID_C, t * CORNER_C), (t * CORNER_C, s * MID_C)]
    return spots


# ---------------------------------------------------------------- parts

def slab(c, lod):
    box(c, "Slab", (2 * HALF, 2 * HALF, SLAB_TOP + H), (0, 0, (SLAB_TOP - H) / 2), DARKER,
        bevel=0.04 if lod == 0 else 0)
    if lod == 0:
        # Pedestal plinths under the tanks and the turbine
        for i, sx in enumerate((1, -1)):
            cyl(c, f"TankFooting{i}", TANK_R + 0.15, 0.2, (sx * TANK_X, TANK_Y, SLAB_TOP + 0.1), mat=DARK, segs=24)


def columns(c, lod, height=None):
    top = ROOF_UNDER if height is None else SLAB_TOP + height
    for i, (x, y) in enumerate(column_spots()):
        box(c, f"Column{i}", (COLUMN, COLUMN, top - SLAB_TOP), (x, y, (top + SLAB_TOP) / 2), PAINT,
            bevel=0.02 if lod == 0 else 0)
        if lod == 0:
            # Wider than the column, but not past the block's sides
            px, py = (v - math.copysign(0.1, v) if abs(v) == CORNER_C else v for v in (x, y))
            box(c, f"BasePlate{i}", (COLUMN + 0.2, COLUMN + 0.2, 0.06), (px, py, SLAB_TOP + 0.03), DARK)


def roof(c, lod):
    """Edge beams on the columns, two beams under the tower's footprint, the deck plate, the tower plate, fans."""
    roof_beams(c)
    if lod < 2:
        for i, s in enumerate((1, -1)):
            box(c, f"TowerBeamX{i}", (2 * CORNER_C, 0.4, DECK_UNDER - ROOF_UNDER),
                (0, s * MID_C, (ROOF_UNDER + DECK_UNDER) / 2), DARK)
            box(c, f"TowerBeamY{i}", (0.4, 2 * CORNER_C, DECK_UNDER - ROOF_UNDER),
                (s * MID_C, 0, (ROOF_UNDER + DECK_UNDER) / 2), DARK)
    box(c, "Deck", (2 * HALF, 2 * HALF, DECK_TOP - DECK_UNDER), (0, 0, (DECK_UNDER + DECK_TOP) / 2), DARKER,
        bevel=0.03 if lod == 0 else 0)
    # The tower's footprint: a raised plate the segments stand on (the block's top, so no face lies on another)
    box(c, "TowerPlate", (2 * MID_C + 0.4, 2 * MID_C + 0.4, H - DECK_TOP), (0, 0, (DECK_TOP + H) / 2), PAINT,
        bevel=0.02 if lod == 0 else 0)
    if lod < 2:
        for i, (sx, sy) in enumerate(SIDES):
            fan(c, f"Fan{i}", sx * FAN_C, sy * FAN_C, lod)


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


def tanks(c, lod, height=None):
    """The hot tank (Left, bare insulation cladding) and the cold tank (Right, painted)."""
    top = TANK_TOP if height is None else SLAB_TOP + height
    segs = (32, 16, 12)[lod]
    for i, (sx, mat) in enumerate(((1, STEEL), (-1, PAINT))):
        x = sx * TANK_X
        cyl(c, f"Tank{i}", TANK_R, top - SLAB_TOP, (x, TANK_Y, (top + SLAB_TOP) / 2), mat=mat, segs=segs)
        if height is not None:
            continue
        cyl(c, f"TankRoof{i}", TANK_R, 0.6, (x, TANK_Y, top + 0.3), mat=mat, segs=segs, r2=0.5)
        if lod == 2:
            continue
        cyl(c, f"TankNozzle{i}", 0.35, 0.3, (x, TANK_Y, top + 0.75), mat=DARK, segs=12)
        if lod == 0:
            for k, z in enumerate((-2.2, -0.6, 1.0)):
                cyl(c, f"TankBand{i}{k}", TANK_R + 0.04, 0.12, (x, TANK_Y, z), mat=DARK, segs=segs)
            # Ladder up the outer side
            for k, dy in enumerate((-0.25, 0.25)):
                rod(c, f"TankLadder{i}{k}", (x + sx * (TANK_R + 0.25), TANK_Y + dy, SLAB_TOP),
                    (x + sx * (TANK_R + 0.25), TANK_Y + dy, top), 0.03, DARK, segs=6)


def risers(c, lod):
    """The tower's risers down through the roof, an elbow each into its tank's inner side."""
    segs = 12 if lod == 0 else 6
    z = 1.2
    for i, sx in enumerate((1, -1)):
        x = sx * RISER_X
        shell = sx * (TANK_X - math.sqrt(TANK_R ** 2 - (RISER_Y - TANK_Y) ** 2))
        rod(c, f"Riser{i}", (x, RISER_Y, z), (x, RISER_Y, H), RISER_R, PAINT, segs=segs)
        rod(c, f"RiserIn{i}", (x, RISER_Y, z), (shell, RISER_Y, z), RISER_R, PAINT, segs=segs)
        if lod == 0:
            cyl(c, f"RiserElbow{i}", RISER_R + 0.03, 0.32, (x, RISER_Y, z), mat=DARK, segs=12)
            cyl(c, f"RiserFlange{i}", RISER_R + 0.06, 0.06, (shell - sx * 0.03, RISER_Y, z), axis="X", mat=DARK,
                segs=12)


def steam_generator(c, lod):
    """Evaporator (large, low) and superheater (small, above) on saddles, along X."""
    segs = (24, 12, 8)[lod]
    shells = (("Evaporator", 0.85, -2.25, 7.0), ("Superheater", 0.5, -0.55, 6.0))
    for name, r, z, length in shells:
        cyl(c, name, r, length, (0, SG_Y, z), axis="X", mat=PAINT, segs=segs)
        if lod == 2:
            continue
        for k, sx in enumerate((1, -1)):
            cyl(c, f"{name}Head{k}", r * 0.9, 0.3, (sx * (length / 2 + 0.15), SG_Y, z), axis="X", mat=DARK,
                segs=segs, r2=r * 0.5 if sx > 0 else r * 0.9)
    if lod == 2:
        return
    for k, x in enumerate((-2.4, 2.4)):
        box(c, f"Saddle{k}", (0.3, 1.4, -2.25 - SLAB_TOP - 0.5), (x, SG_Y, (SLAB_TOP - 2.25 - 0.5) / 2), DARK)
        box(c, f"Strut{k}", (0.2, 0.2, 1.1), (x, SG_Y, -1.4), DARK)
    # Hot salt from the hot tank into the superheater, cold salt back from the evaporator to the cold tank,
    # main steam from the superheater to the turbine
    r = 0.12 if lod == 0 else 0.1
    s = 8 if lod == 0 else 6
    rod(c, "HotSalt", (TANK_X - 1.2, TANK_Y - TANK_R + 0.2, -0.55), (3.0, SG_Y, -0.55), r, PAINT, segs=s)
    rod(c, "ColdSalt", (-3.5, SG_Y, -2.25), (-TANK_X + 1.0, TANK_Y - TANK_R + 0.1, -2.6), r, PAINT, segs=s)
    rod(c, "SteamUp", (-3.0, SG_Y, -0.55), (-3.0, SG_Y, 0.6), r, STEEL, segs=s)
    rod(c, "SteamOver", (-3.0, SG_Y, 0.6), (-3.0, TURB_Y, 0.6), r, STEEL, segs=s)
    rod(c, "SteamDown", (-3.0, TURB_Y, 0.6), (-3.0, TURB_Y, TURB_Z + 1.1), r, STEEL, segs=s)


def turbine(c, lod):
    """Pedestal, high- and low-pressure casings, generator with cooling ribs, exciter, along X."""
    segs = (24, 12, 8)[lod]
    box(c, "Pedestal", (11.0, 2.4, TURB_Z - 1.0 - SLAB_TOP), (0, TURB_Y, (SLAB_TOP + TURB_Z - 1.0) / 2), DARK,
        bevel=0.03 if lod == 0 else 0)
    # High pressure (Right, -X) widening into low pressure
    cyl(c, "HPCasing", 0.65, 2.6, (-4.0, TURB_Y, TURB_Z), axis="X", mat=PAINT, segs=segs, r2=0.95)
    cyl(c, "LPCasing", 1.15, 2.6, (-1.4, TURB_Y, TURB_Z), axis="X", mat=PAINT, segs=segs)
    cyl(c, "Generator", 1.0, 3.4, (2.2, TURB_Y, TURB_Z), axis="X", mat=PAINT, segs=segs)
    cyl(c, "Exciter", 0.5, 0.9, (4.55, TURB_Y, TURB_Z), axis="X", mat=DARK, segs=segs)
    if lod == 2:
        return
    cyl(c, "Shaft", 0.18, 10.6, (0, TURB_Y, TURB_Z), axis="X", mat=STEEL, segs=12)
    for k, x in enumerate((-5.15, -2.75, -0.05, 0.4, 4.0, 5.1)):
        box(c, f"Bearing{k}", (0.35, 0.8, 0.75), (x, TURB_Y, TURB_Z - 0.62), DARK)
    if lod == 0:
        for k in range(7):
            cyl(c, f"Rib{k}", 1.06, 0.1, (0.8 + k * 0.47, TURB_Y, TURB_Z), axis="X", mat=DARK, segs=segs)
        # Split line flanges on the casings
        box(c, "HPFlange", (2.6, 2.0, 0.08), (-4.0, TURB_Y, TURB_Z), DARK)
        box(c, "LPFlange", (2.6, 2.42, 0.08), (-1.4, TURB_Y, TURB_Z), DARK)
        # Exhaust down to the condenser under the pedestal, and the control cabinets beside it
        box(c, "Exhaust", (1.8, 1.4, 0.5), (-1.4, TURB_Y, TURB_Z - 1.2), DARK)
        for k in range(3):
            box(c, f"Cabinet{k}", (0.8, 0.6, 2.0), (5.4, -1.6 - k * 0.85, SLAB_TOP + 1.0), DARKER)
            box(c, f"CabinetDoor{k}", (0.02, 0.5, 1.7), (5.0, -1.6 - k * 0.85, SLAB_TOP + 1.0), DARK)


def braces(c, lod, faces=("left", "right", "back")):
    """An X in each side bay between a corner column and the next, on the sides and the back's outer bays."""
    z0, z1 = SLAB_TOP + 0.2, ROOF_UNDER - 0.2
    turns = {"back": 0, "left": -math.pi / 2, "right": math.pi / 2}
    a, b = MID_C + COLUMN / 2, CORNER_C - COLUMN / 2
    segs = 6 if lod == 0 else 4
    for face in faces:
        t = Matrix.Rotation(turns[face], 4, "Z")
        bays = ((a, b), (-b, -a)) if face == "back" else ((a, b), (-b, -a), (-MID_C + COLUMN / 2, MID_C - COLUMN / 2))
        for j, (u0, u1) in enumerate(bays):
            for k, (p, q) in enumerate(((u0, u1), (u1, u0))):
                rod(c, f"Brace{face}{j}{k}", (p, CORNER_C, z0), (q, CORNER_C, z1), 0.05, STEEL, segs=segs, matrix=t)
            if face != "back" or lod == 0:
                box(c, f"Girt{face}{j}", (u1 - u0, 0.2, 0.25), ((u0 + u1) / 2, CORNER_C, 0), DARK, matrix=t)


def collisions(c):
    """Ten shapes: slab, deck, both tanks, the turbine on its pedestal, the steam generator, four corner columns.
    The other columns, braces and pipes have none."""
    box(c, "ColSlab", (2 * HALF, 2 * HALF, SLAB_TOP + H), (0, 0, (SLAB_TOP - H) / 2), collision=True)
    box(c, "ColDeck", (2 * HALF, 2 * HALF, H - ROOF_UNDER), (0, 0, (ROOF_UNDER + H) / 2), collision=True)
    for i, sx in enumerate((1, -1)):
        cyl(c, f"ColTank{i}", TANK_R, TANK_TOP + 0.6 - SLAB_TOP, (sx * TANK_X, TANK_Y, (TANK_TOP + 0.6 + SLAB_TOP) / 2),
            segs=24, collision=True)
    box(c, "ColTurbine", (11.0, 2.4, TURB_Z + 1.15 - SLAB_TOP), (0, TURB_Y, (SLAB_TOP + TURB_Z + 1.15) / 2),
        collision=True)
    box(c, "ColSteamGen", (7.0, 1.7, -0.05 - SLAB_TOP), (0, SG_Y, (SLAB_TOP - 0.05) / 2), collision=True)
    for i, (sx, sy) in enumerate(SIDES):
        box(c, f"ColColumn{i}", (COLUMN, COLUMN, ROOF_UNDER - SLAB_TOP),
            (sx * CORNER_C, sy * CORNER_C, (ROOF_UNDER + SLAB_TOP) / 2), collision=True)


# ---------------------------------------------------------------- models

def full(c, lod, m=None):
    start = len(c.objects)
    slab(c, lod)
    columns(c, lod)
    roof(c, lod)
    tanks(c, lod)
    steam_generator(c, lod)
    turbine(c, lod)
    if lod < 2:
        risers(c, lod)
        braces(c, lod)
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
    # Build stages: slab, column stubs and the lower tank rings; frame, roof beams, tanks and turbine pedestal;
    # everything but the roof plate, fans, braces and pipes
    bs1 = collection("BS1")
    slab(bs1, 0)
    columns(bs1, 0, height=1.0)
    tanks(bs1, 0, height=0.8)
    bs2 = collection("BS2")
    slab(bs2, 0)
    columns(bs2, 0)
    tanks(bs2, 0)
    roof_beams(bs2)
    bs3 = collection("BS3")
    slab(bs3, 0)
    columns(bs3, 0)
    roof_beams(bs3)
    tanks(bs3, 0)
    steam_generator(bs3, 1)
    turbine(bs3, 1)
    for n in (1, 2, 3):
        c = collection(f"BS{n} LOD1", LOD1_DIST * 2)
        slab(c, 2)
        columns(c, 2, height=1.0 if n == 1 else None)
        tanks(c, 2, height=0.8 if n == 1 else None)
        if n > 1:
            roof_beams(c)
        if n == 3:
            turbine(c, 2)
            steam_generator(c, 2)
    # No MountPoints collection: the definition keeps its mountpoints, written by hand.
    save("QST_LG_TowerBase")


def roof_beams(c):
    """The roof's edge beams on the columns."""
    for i, (x, y, sx, sy) in enumerate(((0, CORNER_C, 2 * HALF, COLUMN), (0, -CORNER_C, 2 * HALF, COLUMN),
                                         (CORNER_C, 0, COLUMN, 2 * HALF), (-CORNER_C, 0, COLUMN, 2 * HALF))):
        box(c, f"EdgeBeam{i}", (sx, sy, DECK_UNDER - ROOF_UNDER), (x, y, (ROOF_UNDER + DECK_UNDER) / 2), PAINT)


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
