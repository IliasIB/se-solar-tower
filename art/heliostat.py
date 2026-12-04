"""Heliostat models (phase 4): the static base, the azimuth mount and the mirror, with LODs and build stages.

Run headless; writes .blend files into art/models/:

    blender -b --factory-startup --python art/heliostat.py

Then build them (commands in the docstring's end, also printed at the end of the run). Axes as tools/mwm_build.py
reads them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up; the block (2x2x2 large cells, 5 m) is
centred on the origin, so its floor is at z = -2.5.

What the code expects (HeliostatLogic.cs): the block has a subpart "Azimuth" that turns about its Up, and that
subpart has a subpart "Elevation" that turns about its X axis; the mirror faces the subpart's Front at rest and the
code parks it facing Up. The elevation axis passes through the block's centre, so everything on the mirror stays
within 2.5 m of the centre (inside the block's cells) whatever the angles.

Clearances, for mirror elevations from facing the horizon to facing straight up: the mirror's structure sits at
least 0.29 m in front of its axis wherever it is closer than 0.6 m to the azimuth axis or the yoke, and everything
static or on the yoke stays inside that envelope (pedestal r 0.2, slew drive r 0.25, bearings r 0.17).

Build (from the repo root):

    O=QuasarSolarTowers/Content/Models/QST
    python3 tools/mwm_build.py art/models/QST_LG_Heliostat_Mirror.blend --subpart --out $O
    python3 tools/mwm_build.py art/models/QST_LG_Heliostat_Azimuth.blend --subpart --out $O
    python3 tools/mwm_build.py art/models/QST_LG_Heliostat.blend --out $O
    python3 tools/mwm_build.py art/models/QST_LG_Heliostat_Preview.blend --icon-only \\
        --icon QuasarSolarTowers/Content/Textures/GUI/Icons/QST_LG_Heliostat.dds
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "models")

# Vanilla materials (Mod SDK library). Colorable = takes the block's paint colour.
PAINT = "PaintedMetal_Colorable"
DARK = "PaintedMetal_VeryDark"
DARKER = "PaintedMetal_Darker"
STEEL = "Metal_Dull"
MIRROR = "Chrome"

FLOOR = -2.5
PIVOT_Z = -0.77          # top of the pedestal, in block axes (the yoke is modelled from here up)
AXIS_H = -PIVOT_Z        # height of the elevation axis above the pedestal top (the axis is the block's centre)

# Mirror layout, in the mirror's own axes (front = -Y, the elevation axis = X through the origin)
PITCH = 1.1              # facet grid pitch
FACET = 1.06             # facet side (4 cm gaps)
FACE_Y = -0.42           # front face of the glass
GLASS = 0.02
BACKING = 0.03
LOD1_DIST = 30
LOD2_DIST = 100


# ---------------------------------------------------------------- scene helpers

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
    return m


def collection(name, lod_distance=None):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    if lod_distance is not None:
        c["lod_distance"] = float(lod_distance)
    return c


UV_METRES = 1.25         # metres of surface per UV unit (vanilla materials are tiling textures; not tuned)


def box_uv(bm):
    """Box projection: each face is mapped on the plane it faces most. MwmBuilder refuses meshes without UVs."""
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        u, v = [(1, 2), (0, 2), (0, 1)][a]
        for loop in f.loops:
            co = loop.vert.co
            loop[uv].uv = (co[u] / UV_METRES, co[v] / UV_METRES)


def _finish(coll, name, bm, mat, smooth=False, sharp_angle=None):
    bm.normal_update()
    box_uv(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if mat:
        me.materials.append(material(mat))
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        if sharp_angle is not None:
            # Hard edges between faces that meet at more than sharp_angle: caps stay flat, sides stay round.
            me.update()
            bm2 = bmesh.new()
            bm2.from_mesh(me)
            for e in bm2.edges:
                if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp_angle):
                    e.smooth = False
            bm2.to_mesh(me)
            bm2.free()
    return o


def box(coll, name, size, loc, mat=None, bevel=0.0, matrix=None, collision=False):
    """Box of size (x, y, z) centred at loc; matrix (optional) is applied after, e.g. to rotate a group."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES")
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    o = _finish(coll, name, bm, None if collision else mat)
    if collision:
        rigid(o, "BOX")
    return o


def cyl(coll, name, r, depth, loc, axis="Z", mat=None, segs=16, r2=None, matrix=None, rot=0.0):
    """Cylinder (or truncated cone with top radius r2) of the given depth along axis, centred at loc."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    if rot:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot, 3, "Z"))
    if axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    elif axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    return _finish(coll, name, bm, mat, smooth=segs > 8, sharp_angle=40)


def rod(coll, name, a, b, r, mat, segs=8, matrix=None):
    """Round bar from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r,
                          depth=d.length)
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    bmesh.ops.translate(bm, vec=(a + b) / 2, verts=bm.verts)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    return _finish(coll, name, bm, mat, smooth=True, sharp_angle=40)


def rigid(o, shape):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    o.rigid_body.collision_shape = shape
    o.select_set(False)


def subpart_empty(coll, name, file, loc):
    e = bpy.data.objects.new("subpart_" + name, None)
    e.location = loc
    e.empty_display_size = 0.5
    e["file"] = file
    coll.objects.link(e)
    return e


def save(name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("wrote", path)


# ---------------------------------------------------------------- parts
# Each part function builds one piece at a level of detail (0 = full, 1, 2 = far) into a collection, optionally
# moved by a matrix (used for the preview and for the frame on the third build stage).

def base(c, lod, stage=3, m=None):
    """Static part on the block: footing, pedestal, the fixed half of the slew bearing."""
    segs = (24, 12, 8)[lod]
    # Footing: a cast pad in the middle and four I-beam legs out to foot plates in the corners
    box(c, "Pad", (1.3, 1.3, 0.25), (0, 0, FLOOR + 0.125), DARKER, bevel=0.03 if lod == 0 else 0, matrix=m)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        rot = Matrix.Translation((0, 0, 0)) @ Matrix.Rotation(math.atan2(sy, sx), 4, "Z")
        mm = rot if m is None else m @ rot
        if lod < 2:
            box(c, f"Leg{i}", (2.6, 0.14, 0.14), (1.55, 0, FLOOR + 0.07), PAINT, matrix=mm)
            box(c, f"Foot{i}", (0.5, 0.5, 0.05), (2.8, 0, FLOOR + 0.025), DARK, matrix=mm)
            if lod == 0:
                box(c, f"LegFlangeT{i}", (2.6, 0.22, 0.025), (1.55, 0, FLOOR + 0.1525), PAINT, matrix=mm)
                box(c, f"LegFlangeB{i}", (2.6, 0.22, 0.025), (1.55, 0, FLOOR + 0.0125), PAINT, matrix=mm)
                for j, (bx, by) in enumerate(((2.65, 0.15), (2.65, -0.15), (2.95, 0.15), (2.95, -0.15))):
                    cyl(c, f"FootBolt{i}{j}", 0.025, 0.06, (bx, by, FLOOR + 0.07), mat=STEEL, segs=6, matrix=mm)
        else:
            box(c, f"Leg{i}", (3.3, 0.14, 0.12), (1.2, 0, FLOOR + 0.06), PAINT, matrix=mm)
    top = FLOOR + 0.25
    if stage < 2:
        # First build stage: the footing and the base flange with its anchor bolts
        cyl(c, "Flange", 0.32, 0.06, (0, 0, top + 0.03), mat=DARK, segs=segs, matrix=m)
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            cyl(c, f"Anchor{k}", 0.03, 0.18, (0.26 * math.cos(a), 0.26 * math.sin(a), top + 0.09),
                mat=STEEL, segs=6, matrix=m)
        return
    # Pedestal: flared foot, tube, a cable conduit up its back
    cyl(c, "Flange", 0.32, 0.06, (0, 0, top + 0.03), mat=DARK, segs=segs, matrix=m)
    cyl(c, "Flare", 0.3, 0.3, (0, 0, top + 0.06 + 0.15), mat=PAINT, segs=segs, r2=0.2, matrix=m)
    t0, t1 = top + 0.36, PIVOT_Z - 0.1
    cyl(c, "Pedestal", 0.2, t1 - t0, (0, 0, (t0 + t1) / 2), mat=PAINT, segs=segs, matrix=m)
    cyl(c, "BearingFixed", 0.25, 0.1, (0, 0, PIVOT_Z - 0.05), mat=DARK, segs=segs, matrix=m)
    if lod == 0:
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            cyl(c, f"Anchor{k}", 0.035, 0.05, (0.27 * math.cos(a), 0.27 * math.sin(a), top + 0.085),
                mat=STEEL, segs=6, matrix=m)
        rod(c, "Conduit", (0, 0.235, top + 0.4), (0, 0.235, PIVOT_Z - 0.3), 0.03, DARK, matrix=m)
        cyl(c, "ConduitBox", 0.07, 0.1, (0, 0.24, PIVOT_Z - 0.25), mat=DARK, segs=8, matrix=m)
        cyl(c, "PedestalRing", 0.215, 0.05, (0, 0, t1 - 0.05), mat=DARK, segs=segs, matrix=m)


def yoke(c, lod, m=None):
    """Azimuth mount, in the azimuth subpart's axes (origin on top of the pedestal, the elevation axis at
    z = AXIS_H): slew drive, yoke arms with the elevation bearings and gearbox, and the control cabinet."""
    segs = (24, 12, 8)[lod]
    cyl(c, "SlewRing", 0.25, 0.12, (0, 0, 0.06), mat=DARK, segs=segs, matrix=m)
    box(c, "Turntable", (0.5, 0.46, 0.22), (0, 0, 0.23), PAINT, bevel=0.02 if lod == 0 else 0, matrix=m)
    ah = AXIS_H
    for i, x in enumerate((0.5, -0.5)):
        box(c, f"Arm{i}", (0.12, 0.28, ah - 0.3), (x, 0, 0.3 + (ah - 0.3) / 2), PAINT,
            bevel=0.015 if lod == 0 else 0, matrix=m)
        cyl(c, f"Bearing{i}", 0.17, 0.18, (x, 0, ah), axis="X", mat=DARK, segs=segs, matrix=m)
    box(c, "YokeBeam", (1.12, 0.24, 0.1), (0, 0, 0.35), PAINT, matrix=m)
    if lod == 2:
        return
    # Elevation gearbox and motor outside the left arm
    box(c, "ElevGearbox", (0.2, 0.36, 0.42), (0.68, 0, ah - 0.05), DARK, bevel=0.02 if lod == 0 else 0, matrix=m)
    cyl(c, "ElevMotor", 0.08, 0.3, (0.68, 0.3, ah - 0.15), axis="Y", mat=DARKER, segs=segs // 2, matrix=m)
    # Slew motor and the control cabinet behind (the mirror never swings behind its yoke)
    cyl(c, "SlewMotor", 0.08, 0.3, (0.12, 0.33, 0.2), axis="Y", mat=DARKER, segs=segs // 2, matrix=m)
    box(c, "Cabinet", (0.36, 0.16, 0.4), (-0.15, 0.33, 0.32), PAINT, bevel=0.015 if lod == 0 else 0, matrix=m)
    if lod == 0:
        box(c, "CabinetDoor", (0.3, 0.01, 0.34), (-0.15, 0.415, 0.32), DARK, matrix=m)
        cyl(c, "SlewMotorCap", 0.085, 0.04, (0.12, 0.48, 0.2), axis="Y", mat=DARK, segs=12, matrix=m)
        cyl(c, "ElevMotorCap", 0.085, 0.04, (0.68, 0.45, ah - 0.15), axis="Y", mat=DARK, segs=12, matrix=m)
        for i, x in enumerate((0.5, -0.5)):
            cyl(c, f"BearingCap{i}", 0.12, 0.2, (x, 0, ah), axis="X", mat=STEEL, segs=12, matrix=m)


def facet_centres():
    for ix in range(4):
        for iz in range(4):
            x, z = (ix - 1.5) * PITCH, (iz - 1.5) * PITCH
            if abs(x) > PITCH and abs(z) > PITCH:
                continue  # corners left out: an octagon that stays inside the block when it turns
            yield ix, iz, x, z


def mirror(c, lod, glass=True, m=None):
    """Mirror on its torque tube, in the mirror subpart's axes (origin on the elevation axis, front = -Y)."""
    segs = (16, 10, 8)[lod]
    back = FACE_Y + GLASS + BACKING    # back of the facets, -0.37
    if lod == 2:
        if glass:
            r = 2 * PITCH - (PITCH - FACET) / 2
            r /= math.cos(math.pi / 8)
            cyl(c, "Glass", r, GLASS, (0, FACE_Y + GLASS / 2, 0), axis="Y", mat=MIRROR, segs=8, rot=math.pi / 8,
                matrix=m)
            cyl(c, "Backing", r, BACKING, (0, FACE_Y + GLASS + BACKING / 2, 0), axis="Y", mat=PAINT, segs=8,
                rot=math.pi / 8, matrix=m)
        cyl(c, "TorqueTube", 0.13, 3.2, (0, 0, 0), axis="X", mat=PAINT, segs=segs, matrix=m)
        for i, x in enumerate((0.95, -0.95)):
            box(c, f"Rafter{i}", (0.1, 0.25, 4.0), (x, -0.245, 0), PAINT, matrix=m)
        return
    if glass:
        for ix, iz, x, z in facet_centres():
            box(c, f"Glass{ix}{iz}", (FACET, GLASS, FACET), (x, FACE_Y + GLASS / 2, z), MIRROR, matrix=m)
            box(c, f"Backing{ix}{iz}", (FACET, BACKING, FACET), (x, FACE_Y + GLASS + BACKING / 2, z), PAINT,
                bevel=0.008 if lod == 0 else 0, matrix=m)
    # Purlins (along X) behind the facet rows, rafters (along Z) behind them, then brackets and struts to the tube
    for iz in range(4):
        z = (iz - 1.5) * PITCH
        half = 2 * PITCH - 0.08 if abs(z) < PITCH else PITCH - 0.06
        box(c, f"Purlin{iz}", (2 * half, 0.08, 0.08), (0, back + 0.04, z), DARK, matrix=m)
    rafter_y = back + 0.08 + 0.05
    for i, (x, half) in enumerate(((0.95, 2.1), (-0.95, 2.1), (1.85, 1.05), (-1.85, 1.05))):
        box(c, f"Rafter{i}", (0.1, 0.1, 2 * half), (x, rafter_y, 0), PAINT, matrix=m)
    cyl(c, "TorqueTube", 0.13, 3.2, (0, 0, 0), axis="X", mat=PAINT, segs=segs, matrix=m)
    for i, x in enumerate((0.95, -0.95)):
        box(c, f"Bracket{i}", (0.12, -rafter_y + 0.05, 0.3), (x, rafter_y / 2, 0), DARK, matrix=m)
        if lod == 0:
            for j, z in enumerate((1.75, -1.75)):
                rod(c, f"Strut{i}{j}", (x, -0.05, math.copysign(0.12, z)), (x, rafter_y, z), 0.035, STEEL,
                    matrix=m)
    for i, x in enumerate((1.85, -1.85)):
        # Outer rafters hang from the purlins only; a short strut ties them back to the tube's ends
        if lod == 0:
            rod(c, f"OuterStrut{i}", (math.copysign(1.55, x), -0.05, 0), (x, rafter_y, 0), 0.03, STEEL, matrix=m)
    for i, x in enumerate((1.6, -1.6)):
        cyl(c, f"TubeCap{i}", 0.16, 0.04, (x, 0, 0), axis="X", mat=DARK, segs=segs, matrix=m)


# ---------------------------------------------------------------- models

def to_mirror(az=0.0, el=0.0):
    """Block axes from mirror axes, with the mount turned az about Up and the mirror tilted el (radians, + = face
    up) — the same angles the code uses, sign aside."""
    return (Matrix.Translation((0, 0, PIVOT_Z)) @ Matrix.Rotation(az, 4, "Z") @
            Matrix.Translation((0, 0, AXIS_H)) @ Matrix.Rotation(-el, 4, "X"))


def to_yoke(az=0.0):
    return Matrix.Translation((0, 0, PIVOT_Z)) @ Matrix.Rotation(az, 4, "Z")


def collisions(c):
    box(c, "ColPad", (1.3, 1.3, 0.25), (0, 0, FLOOR + 0.125), collision=True)
    for i, a in enumerate((45, 135)):
        box(c, f"ColLegs{i}", (6.6, 0.14, 0.14), (0, 0, FLOOR + 0.07),
            matrix=Matrix.Rotation(math.radians(a), 4, "Z"), collision=True)
    h = PIVOT_Z - (FLOOR + 0.25)
    box(c, "ColPedestal", (0.4, 0.4, h), (0, 0, FLOOR + 0.25 + h / 2), collision=True)


def block_model():
    reset()
    main = collection("Main")
    base(main, 0)
    collisions(main)
    # Both subpart dummies sit at the block's centre, which lies on both turning axes. A subpart_ empty below the
    # origin came out of MwmBuilder with its height negated (+0.77 instead of -0.77, read with mwm_info.py; cause
    # not found, a small test file came out right), so the mount's mesh is lowered inside its own model instead.
    subpart_empty(main, "Azimuth", "QST_LG_Heliostat_Azimuth", (0, 0, 0))
    for n, dist in ((1, LOD1_DIST), (2, LOD2_DIST)):
        c = collection(f"LOD{n}", dist)
        base(c, n)  # subparts come from the main model's dummies only
    # Build stages: footing and anchors; pedestal and mount; the bare mirror frame parked face-up
    bs1 = collection("BS1")
    base(bs1, 0, stage=1)
    bs2 = collection("BS2")
    base(bs2, 0)
    yoke(bs2, 1, m=to_yoke())
    bs3 = collection("BS3")
    base(bs3, 0)
    yoke(bs3, 0, m=to_yoke())
    mirror(bs3, 0, glass=False, m=to_mirror(el=math.pi / 2))
    for n in (1, 2, 3):
        c = collection(f"BS{n} LOD1", LOD1_DIST * 2)
        if n == 1:
            base(c, 2, stage=1)
        else:
            base(c, 2)
            yoke(c, 2, m=to_yoke())
        if n == 3:
            mirror(c, 2, glass=False, m=to_mirror(el=math.pi / 2))
    # No MountPoints collection: the static part alone does not fill the block's 2x2x2 cells (the mirror is a
    # subpart), so mwm_build.py would work out the wrong Size. The definition keeps its whole-bottom mountpoint.
    save("QST_LG_Heliostat")


def azimuth_model():
    reset()
    main = collection("Main")
    down = Matrix.Translation((0, 0, PIVOT_Z))  # origin on the elevation axis, at the block's centre
    yoke(main, 0, m=down)
    subpart_empty(main, "Elevation", "QST_LG_Heliostat_Mirror", (0, 0, 0))
    for n, dist in ((1, LOD1_DIST), (2, LOD2_DIST)):
        c = collection(f"LOD{n}", dist)
        yoke(c, n, m=down)
    save("QST_LG_Heliostat_Azimuth")


def mirror_model():
    reset()
    main = collection("Main")
    mirror(main, 0)
    for n, dist in ((1, LOD1_DIST), (2, LOD2_DIST)):
        mirror(collection(f"LOD{n}", dist), n)
    save("QST_LG_Heliostat_Mirror")


def preview(name, az, el, lod=0, turn=0.0):
    """Everything in one model at fixed angles: for the icon and for review renders (never built as a block).
    turn spins the whole block about Up, to look at it from another side with the icon camera."""
    reset()
    main = collection("Main")
    t = Matrix.Rotation(turn, 4, "Z")
    base(main, lod, m=t)
    yoke(main, lod, m=t @ to_yoke(az))
    mirror(main, lod, m=t @ to_mirror(az, el))
    save(name)


block_model()
azimuth_model()
mirror_model()
preview("QST_LG_Heliostat_Preview", math.radians(-25), math.radians(40))
preview("QST_LG_Heliostat_PreviewBack", math.radians(-25), math.radians(40), turn=math.radians(200))
preview("QST_LG_Heliostat_PreviewFar", math.radians(-25), math.radians(40), lod=2)
print(__doc__[__doc__.index("Build (from"):])
