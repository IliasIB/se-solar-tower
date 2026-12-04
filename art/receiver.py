"""Solar receiver model (phase 4): an external cylindrical receiver on a square deck, with LODs and build stages.

Run headless; writes .blend files into art/models/:

    blender -b --factory-startup --python art/receiver.py

Axes as tools/mwm_build.py reads them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up; the block (3x2x3
large cells, 7.5 x 7.5 x 5 m) is centred on the origin, so its floor is at z = -2.5.

What the code expects (ReceiverLogic.cs, HeliostatLogic.cs): heliostats aim at the block's centre, so the absorber
is centred on the origin; the glow is the vanilla material Emissive4 (set from code), used only on the absorber
tubes of the finished model, never on a build stage. Real receivers of this kind (a ring of vertical tube panels,
headers above and below, heat shields) stand on top of towers like Gemasolar and Crescent Dunes.

Layout, from the floor up: deck (z -2.5..-2.2) with a railing, lower heat shield (-2.2..-1.8), bottom header
(-1.8..-1.5), absorber tubes (-1.5..1.5) on 16 flat panels, top header (1.5..1.8), crown heat shield with a surge
drum (1.8..2.45). Four corner columns carry a top frame (2.2..2.5), so the block reads as filling its cells and has
something to stack on.

Build (from the repo root):

    O=QuasarSolarTowers/Content/Models/QST
    python3 tools/mwm_build.py art/models/QST_LG_SolarReceiver.blend --out $O \\
        --icon QuasarSolarTowers/Content/Textures/GUI/Icons/QST_LG_SolarReceiver.dds
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_parts import (DARK, DARKER, GLOW, PAINT, STEEL, box, collection, cyl, reset, rod,  # noqa: E402
                           save)

HALF = 3.75              # half the block's width
FLOOR = -2.5
DECK_TOP = -2.2
TOP = 2.5
PANELS = 16
APOTHEM = 2.4            # distance from the axis to the tube centres, at the middle of each panel
TUBES = 8                # per panel
TUBE_R = 0.055
TUBE_Z = 1.5             # tubes run from -TUBE_Z to TUBE_Z
HEADER_R = 2.62
HEADER_H = 0.3
COLUMN = 0.4
COLUMN_C = HALF - COLUMN / 2   # column centres
BEAM = 0.3
BEAM_Z = TOP - BEAM / 2
DRUM_R = 0.9
LOD1_DIST = 40
LOD2_DIST = 120


def ngon_r(apothem, n=PANELS):
    """Circumradius of an n-gon with the given apothem."""
    return apothem / math.cos(math.pi / n)


# A 16-gon from create_cone has a corner at angle 0; turning it by half a step puts a flat there, facing panel 0.
FLAT = math.pi / PANELS


# ---------------------------------------------------------------- parts

def deck(c, lod, m=None):
    box(c, "Deck", (2 * HALF, 2 * HALF, DECK_TOP - FLOOR), (0, 0, (FLOOR + DECK_TOP) / 2), DARKER,
        bevel=0.03 if lod == 0 else 0, matrix=m)
    if lod == 2:
        return
    # Edge beams round the deck, between the columns
    for i, (x, y, sx, sy) in enumerate(((0, HALF - 0.1, 2 * COLUMN_C, 0.2), (0, -HALF + 0.1, 2 * COLUMN_C, 0.2),
                                         (HALF - 0.1, 0, 0.2, 2 * COLUMN_C), (-HALF + 0.1, 0, 0.2, 2 * COLUMN_C))):
        box(c, f"Kick{i}", (sx, sy, 0.15), (x, y, DECK_TOP + 0.075), PAINT, matrix=m)


def railing(c, m=None):
    """Hand rails along the deck's edges, between the columns."""
    inset = HALF - 0.12
    span = COLUMN_C - COLUMN / 2
    for side in range(4):
        turn = Matrix.Rotation(side * math.pi / 2, 4, "Z")
        mm = turn if m is None else m @ turn
        for k, x in enumerate((-span / 2, 0, span / 2)):
            rod(c, f"Post{side}{k}", (x, inset, DECK_TOP + 0.15), (x, inset, DECK_TOP + 1.1), 0.03, STEEL, matrix=mm)
        for k, z in enumerate((0.55, 1.1)):
            rod(c, f"Rail{side}{k}", (-span, inset, DECK_TOP + z), (span, inset, DECK_TOP + z), 0.025, STEEL,
                segs=6, matrix=mm)


def columns(c, lod, height=None, m=None):
    """The four corner columns; height (from the deck) for a build stage's stubs."""
    top = TOP - BEAM if height is None else DECK_TOP + height
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        box(c, f"Column{i}", (COLUMN, COLUMN, top - DECK_TOP), (sx * COLUMN_C, sy * COLUMN_C, (DECK_TOP + top) / 2),
            PAINT, bevel=0.02 if lod == 0 else 0, matrix=m)
        if lod == 0 and height is None:
            # Base plates at the foot of each column
            box(c, f"ColumnFoot{i}", (COLUMN + 0.16, COLUMN + 0.16, 0.06),
                (sx * COLUMN_C - sx * 0.08, sy * COLUMN_C - sy * 0.08, DECK_TOP + 0.03), DARK, matrix=m)


def top_frame(c, lod, m=None):
    """Ring of beams on the columns, and four diagonals in to the surge drum."""
    for i, (x, y, sx, sy) in enumerate(((0, COLUMN_C, 2 * HALF, BEAM), (0, -COLUMN_C, 2 * HALF, BEAM),
                                         (COLUMN_C, 0, BEAM, 2 * HALF - 2 * BEAM),
                                         (-COLUMN_C, 0, BEAM, 2 * HALF - 2 * BEAM))):
        box(c, f"TopBeam{i}", (sx, sy, BEAM), (x, y, BEAM_Z), PAINT, bevel=0.015 if lod == 0 else 0, matrix=m)
    if lod == 2:
        return
    d = (DRUM_R - 0.05) / math.sqrt(2)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        rod(c, f"Diagonal{i}", (sx * (COLUMN_C - 0.1), sy * (COLUMN_C - 0.1), BEAM_Z), (sx * d, sy * d, BEAM_Z),
            0.1, DARK, segs=8, matrix=m)


def headers(c, lod, top=True, m=None):
    segs = (PANELS, PANELS, 8)[lod]
    rot = FLAT if segs == PANELS else math.pi / 8
    z = TUBE_Z + HEADER_H / 2
    cyl(c, "HeaderBottom", ngon_r(HEADER_R), HEADER_H, (0, 0, -z), mat=DARK, segs=segs, rot=rot, matrix=m)
    if top:
        cyl(c, "HeaderTop", ngon_r(HEADER_R), HEADER_H, (0, 0, z), mat=DARK, segs=segs, rot=rot, matrix=m)
    if lod == 0:
        # Thin flanges where the headers meet the tubes
        for i, s in enumerate((-1, 1) if top else (-1,)):
            cyl(c, f"HeaderLip{i}", ngon_r(HEADER_R + 0.04), 0.05, (0, 0, s * (TUBE_Z + 0.025)), mat=STEEL,
                segs=segs, rot=rot, matrix=m)


def absorber(c, lod, glow=True, m=None):
    """The tube panels (Emissive4 when glow, so the code can make them glow) on a dark core."""
    mat = GLOW if glow else STEEL
    h = 2 * TUBE_Z
    if lod > 0:
        # Far away the panels are one 16-sided band
        cyl(c, "Absorber", ngon_r(APOTHEM + TUBE_R), h, (0, 0, 0), mat=mat, segs=PANELS, rot=FLAT, matrix=m)
        return
    cyl(c, "Core", ngon_r(APOTHEM - TUBE_R - 0.02), h, (0, 0, 0), mat=DARK, segs=PANELS, rot=FLAT, matrix=m)
    width = 2 * APOTHEM * math.tan(math.pi / PANELS)
    pitch = width / TUBES
    for k in range(PANELS):
        a = k * 2 * math.pi / PANELS
        turn = Matrix.Rotation(a, 4, "Z")
        mm = turn if m is None else m @ turn
        for j in range(TUBES):
            t = (j - (TUBES - 1) / 2) * pitch
            # In the panel's own axes the panel faces +X; t runs along it
            cyl(c, f"Tube{k:02d}{j}", TUBE_R, h, (APOTHEM, t, 0), mat=mat, segs=6, matrix=mm)


def heat_shields(c, lod, crown=True, m=None):
    segs = (PANELS * 2, PANELS, 8)[lod]
    # Lower shield: a skirt from the deck up to the bottom header
    z0, z1 = DECK_TOP, -TUBE_Z - HEADER_H
    cyl(c, "Skirt", 3.0, z1 - z0, (0, 0, (z0 + z1) / 2), mat=PAINT, segs=segs, r2=HEADER_R + 0.05, matrix=m)
    if not crown:
        return
    # Crown: from the top header up to the surge drum
    z0 = TUBE_Z + HEADER_H
    z1 = 2.2
    cyl(c, "Crown", HEADER_R + 0.15, z1 - z0, (0, 0, (z0 + z1) / 2), mat=PAINT, segs=segs, r2=DRUM_R + 0.4,
        matrix=m)
    cyl(c, "CrownLip", HEADER_R + 0.2, 0.06, (0, 0, z0 + 0.03), mat=DARK, segs=segs, matrix=m)
    cyl(c, "Drum", DRUM_R, 0.35, (0, 0, z1 + 0.175 - 0.05), mat=PAINT, segs=segs, matrix=m)
    if lod == 2:
        return
    cyl(c, "DrumCap", DRUM_R - 0.1, 0.06, (0, 0, z1 + 0.3 + 0.03 - 0.05), mat=DARK, segs=segs, matrix=m)
    # Two vent pipes up the crown to the drum
    for i, a in enumerate((math.pi / 4 + math.pi / 2, -math.pi / 4 - math.pi / 2)):
        ca, sa = math.cos(a), math.sin(a)
        rod(c, f"Vent{i}", (2.45 * ca, 2.45 * sa, z0 + 0.12), (1.05 * ca, 1.05 * sa, z1 + 0.05), 0.07, STEEL,
            matrix=m)


def risers(c, m=None):
    """Inlet and outlet pipes: out of the bottom header at the back, then down into the deck."""
    z = -TUBE_Z - HEADER_H / 2
    for i, x in enumerate((0.7, -0.7)):
        rod(c, f"RiserOut{i}", (x, HEADER_R - 0.1, z), (x, 3.2, z), 0.14, PAINT, segs=12, matrix=m)
        rod(c, f"RiserDown{i}", (x, 3.2, z + 0.14), (x, 3.2, DECK_TOP), 0.14, PAINT, segs=12, matrix=m)
        cyl(c, f"RiserElbow{i}", 0.17, 0.32, (x, 3.2, z), mat=DARK, segs=12, matrix=m)
        cyl(c, f"RiserFlange{i}", 0.2, 0.06, (x, 3.2, DECK_TOP + 0.03), mat=DARK, segs=12, matrix=m)


def collisions(c):
    """Ten shapes, the most a model may have: deck, one cylinder for the lower shield, absorber, headers and crown,
    four columns, four beams."""
    box(c, "ColDeck", (2 * HALF, 2 * HALF, DECK_TOP - FLOOR), (0, 0, (FLOOR + DECK_TOP) / 2), collision=True)
    cyl(c, "ColCore", 2.8, 2.4 - DECK_TOP, (0, 0, (DECK_TOP + 2.4) / 2), segs=16, collision=True)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        box(c, f"ColColumn{i}", (COLUMN, COLUMN, TOP - BEAM - DECK_TOP),
            (sx * COLUMN_C, sy * COLUMN_C, (DECK_TOP + TOP - BEAM) / 2), collision=True)
    for i, (x, y, sx, sy) in enumerate(((0, COLUMN_C, 2 * HALF, BEAM), (0, -COLUMN_C, 2 * HALF, BEAM),
                                         (COLUMN_C, 0, BEAM, 2 * HALF - 2 * BEAM),
                                         (-COLUMN_C, 0, BEAM, 2 * HALF - 2 * BEAM))):
        box(c, f"ColBeam{i}", (sx, sy, BEAM), (x, y, BEAM_Z), collision=True)


# ---------------------------------------------------------------- models

def full(c, lod, glow=True, m=None):
    deck(c, lod, m=m)
    columns(c, lod, m=m)
    top_frame(c, lod, m=m)
    heat_shields(c, lod, m=m)
    headers(c, lod, m=m)
    absorber(c, lod, glow=glow, m=m)
    if lod < 2:
        risers(c, m=m)
    if lod == 0:
        railing(c, m=m)


def block_model():
    reset()
    main = collection("Main")
    full(main, 0)
    collisions(main)
    for n, dist in ((1, LOD1_DIST), (2, LOD2_DIST)):
        full(collection(f"LOD{n}", dist), n)
    # Build stages: deck, column stubs and the lower shield; the frame, headers and risers; everything but the crown,
    # the tubes bare steel (Emissive4 only on the finished block)
    bs1 = collection("BS1")
    deck(bs1, 0)
    columns(bs1, 0, height=1.0)
    heat_shields(bs1, 0, crown=False)
    bs2 = collection("BS2")
    deck(bs2, 0)
    columns(bs2, 0)
    top_frame(bs2, 0)
    heat_shields(bs2, 0, crown=False)
    headers(bs2, 0)
    risers(bs2)
    bs3 = collection("BS3")
    deck(bs3, 0)
    columns(bs3, 0)
    top_frame(bs3, 0)
    heat_shields(bs3, 0, crown=False)
    headers(bs3, 0)
    risers(bs3)
    absorber(bs3, 0, glow=False)
    for n in (1, 2, 3):
        c = collection(f"BS{n} LOD1", LOD1_DIST * 2)
        deck(c, 2)
        columns(c, 2, height=1.0 if n == 1 else None)
        heat_shields(c, 2, crown=False)
        if n > 1:
            top_frame(c, 2)
            headers(c, 2)
        if n == 3:
            absorber(c, 2, glow=False)
    # No MountPoints collection: the definition keeps its bottom and top mountpoints, written by hand.
    save("QST_LG_SolarReceiver")


def preview(name, lod=0, turn=0.0, tilt=0.0):
    """The finished model alone, spun about Up (turn) and tipped towards the camera (tilt, to see it from below
    as a heliostat does), for review renders with the icon camera. Never built as a block."""
    reset()
    main = collection("Main")
    full(main, lod, m=Matrix.Rotation(tilt, 4, "X") @ Matrix.Rotation(turn, 4, "Z"))
    save(name)


if __name__ == "__main__":     # segment.py imports the parts for its stacked preview
    block_model()
    preview("QST_LG_SolarReceiver_PreviewBack", turn=math.radians(180))
    preview("QST_LG_SolarReceiver_PreviewBelow", tilt=math.radians(-40))
    preview("QST_LG_SolarReceiver_PreviewFar", lod=2)
    print(__doc__[__doc__.index("Build (from"):])
