"""Tower segment model (phase 4): one storey of the tower's steel shaft, with LODs and build stages.

Run headless; writes .blend files into art/models/:

    blender -b --factory-startup --python art/segment.py

Axes as tools/mwm_build.py reads them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up; the block (3x1x3
large cells, 7.5 x 7.5 x 2.5 m) is centred on the origin, so its floor is at z = -1.25.

Segments stack without limit, so the model repeats seamlessly: the corner columns, the core and the riser pipes run
the full height, and each segment has one ring of beams at its floor (the segment above, or the receiver's deck,
closes the top). The columns and risers sit where the receiver's do (receiver.py), so the tower reads as one
structure: corner columns in line, the two risers at the back carried down to the base.

Layout: four corner columns, a ring of floor beams with an X brace on each face, a 16-sided core shaft tied to the
columns by four struts, two riser pipes at the back clamped to the back beam.

Build (from the repo root):

    O=QuasarSolarTowers/Content/Models/QST
    python3 tools/mwm_build.py art/models/QST_LG_TowerSegment.blend --out $O \\
        --icon QuasarSolarTowers/Content/Textures/GUI/Icons/QST_LG_TowerSegment.dds
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_parts import DARK, DARKER, PAINT, STEEL, box, collection, cyl, reset, rod, save  # noqa: E402
import receiver  # noqa: E402

HALF = receiver.HALF     # 3.75
H = 1.25                 # half the block's height
COLUMN = receiver.COLUMN
COLUMN_C = receiver.COLUMN_C
BEAM = receiver.BEAM
BEAM_Z = -H + BEAM / 2
CORE_R = 1.5
RISER_X = 0.7            # as receiver.risers
RISER_Y = 3.2
RISER_R = 0.14
LOD1_DIST = 40
LOD2_DIST = 120
SIDES = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def ring_beams():
    """Floor beams between the columns: (x, y, size x, size y)."""
    span = 2 * COLUMN_C - COLUMN
    return ((0, COLUMN_C, span, BEAM), (0, -COLUMN_C, span, BEAM), (COLUMN_C, 0, BEAM, span),
            (-COLUMN_C, 0, BEAM, span))


# ---------------------------------------------------------------- parts

def columns(c, lod, height=None):
    top = H if height is None else -H + height
    for i, (sx, sy) in enumerate(SIDES):
        x, y = sx * COLUMN_C, sy * COLUMN_C
        box(c, f"Column{i}", (COLUMN, COLUMN, top + H), (x, y, (top - H) / 2), PAINT,
            bevel=0.02 if lod == 0 else 0)
        if lod == 0:
            # Splice plates at the joint with the segment below
            box(c, f"Splice{i}", (COLUMN + 0.06, COLUMN + 0.06, 0.24), (x, y, -H + 0.12), DARK)


def beams(c, lod):
    for i, (x, y, sx, sy) in enumerate(ring_beams()):
        box(c, f"Beam{i}", (sx, sy, BEAM), (x, y, BEAM_Z), PAINT, bevel=0.015 if lod == 0 else 0)


def braces(c, lod):
    """An X on each face, from the floor beams up to the next segment's."""
    span = COLUMN_C - COLUMN / 2 - 0.05
    inset = COLUMN_C
    z0, z1 = -H + BEAM, H
    segs = 6 if lod == 0 else 4
    for side in range(4):
        turn = Matrix.Rotation(side * math.pi / 2, 4, "Z")
        for k, s in enumerate((1, -1)):
            rod(c, f"Brace{side}{k}", (-s * span, inset, z0), (s * span, inset, z1), 0.05, STEEL, segs=segs,
                matrix=turn)
        if lod == 0:
            box(c, f"Gusset{side}", (0.3, 0.06, 0.3), (0, inset, (z0 + z1) / 2), DARK, matrix=turn)


def core(c, lod):
    segs = (16, 16, 8)[lod]
    cyl(c, "Core", CORE_R, 2 * H, (0, 0, 0), mat=DARKER, segs=segs)
    if lod == 2:
        return
    # A collar at the joint with the segment below
    cyl(c, "Collar", CORE_R + 0.06, 0.2, (0, 0, -H + 0.1), mat=DARK, segs=segs)
    # Struts from each column to the core, on the floor beams' level
    d = (CORE_R - 0.05) / math.sqrt(2)
    for i, (sx, sy) in enumerate(SIDES):
        rod(c, f"Strut{i}", (sx * (COLUMN_C - 0.15), sy * (COLUMN_C - 0.15), BEAM_Z), (sx * d, sy * d, BEAM_Z),
            0.1, DARK, segs=8 if lod == 0 else 6)


def risers(c, lod):
    segs = 12 if lod == 0 else 6
    for i, x in enumerate((RISER_X, -RISER_X)):
        rod(c, f"Riser{i}", (x, RISER_Y, -H), (x, RISER_Y, H), RISER_R, PAINT, segs=segs)
        if lod == 0:
            # Clamp: a collar round the pipe and a bracket to the back beam
            cyl(c, f"Clamp{i}", RISER_R + 0.04, 0.12, (x, RISER_Y, BEAM_Z + 0.4), mat=DARK, segs=12)
            box(c, f"Bracket{i}", (0.1, COLUMN_C - BEAM / 2 - RISER_Y - RISER_R + 0.02, 0.1),
                (x, (RISER_Y + RISER_R + COLUMN_C - BEAM / 2) / 2, BEAM_Z + 0.4), DARK)
            cyl(c, f"Flange{i}", RISER_R + 0.06, 0.06, (x, RISER_Y, -H + 0.03), mat=DARK, segs=12)


def collisions(c):
    """Nine shapes: four columns, the core, four floor beams. The braces and pipes have none."""
    for i, (sx, sy) in enumerate(SIDES):
        box(c, f"ColColumn{i}", (COLUMN, COLUMN, 2 * H), (sx * COLUMN_C, sy * COLUMN_C, 0), collision=True)
    cyl(c, "ColCore", CORE_R, 2 * H, (0, 0, 0), segs=16, collision=True)
    for i, (x, y, sx, sy) in enumerate(ring_beams()):
        box(c, f"ColBeam{i}", (sx, sy, BEAM), (x, y, BEAM_Z), collision=True)


# ---------------------------------------------------------------- models

def full(c, lod):
    columns(c, lod)
    beams(c, lod)
    core(c, lod)
    if lod < 2:
        braces(c, lod)
        risers(c, lod)


def block_model():
    reset()
    main = collection("Main")
    full(main, 0)
    collisions(main)
    for n, dist in ((1, LOD1_DIST), (2, LOD2_DIST)):
        full(collection(f"LOD{n}", dist), n)
    # Build stages: floor beams and column stubs; full columns, core and struts; everything but the risers
    bs1 = collection("BS1")
    beams(bs1, 0)
    columns(bs1, 0, height=0.8)
    bs2 = collection("BS2")
    beams(bs2, 0)
    columns(bs2, 0)
    core(bs2, 0)
    bs3 = collection("BS3")
    beams(bs3, 0)
    columns(bs3, 0)
    core(bs3, 0)
    braces(bs3, 0)
    for n in (1, 2, 3):
        c = collection(f"BS{n} LOD1", LOD1_DIST * 2)
        beams(c, 2)
        columns(c, 2, height=0.8 if n == 1 else None)
        if n > 1:
            core(c, 2)
    # No MountPoints collection: the definition keeps its mountpoints, written by hand.
    save("QST_LG_TowerSegment")


def stack_preview(name, count=3, turn=0.0):
    """A receiver on a stack of segments, for review renders with the icon camera. Never built as a block."""
    reset()
    main = collection("Main")
    t = Matrix.Rotation(turn, 4, "Z")
    receiver.full(main, 0, m=t)
    # The receiver is centred on the origin with its floor at -2.5; segments go below
    for k in range(count):
        part = collection(f"Segment{k}")
        full(part, 0)
        m = t @ Matrix.Translation((0, 0, receiver.FLOOR - H - 2 * H * k))
        for o in part.objects:
            o.data.transform(m)
            main.objects.link(o)
            part.objects.unlink(o)
    save(name)


if __name__ == "__main__":
    block_model()
    stack_preview("QST_LG_TowerSegment_PreviewStack")
    stack_preview("QST_LG_TowerSegment_PreviewStackBack", turn=math.radians(180))
    print(__doc__[__doc__.index("Build (from"):])
