"""Placeholder models for phase 2: plain boxes with the real block sizes, collision, mountpoints and subparts.

Run headless; writes one .blend per model into art/placeholders/:

    blender -b --factory-startup --python art/placeholders.py

Then build each with tools/mwm_build.py (see the commands printed at the end). Axes as tools/mwm_build.py reads
them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up; each block's model is centred on the origin.
"""
import os
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "placeholders")
CELL = 2.5

BODY = "PaintedMetal_Darker"
DARK = "PaintedMetal_VeryDark"
MIRROR = "Chrome"
GLOW = "Emissive4"


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
    return m


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def box(coll, name, size, loc, mat=None, collision=False):
    """Axis-aligned box: size (x, y, z) in metres, loc its centre."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    if collision:
        bpy.context.view_layer.objects.active = o
        bpy.ops.rigidbody.object_add(type="PASSIVE")
        o.rigid_body.collision_shape = "BOX"
    elif mat:
        o.data.materials.append(material(mat))
    return o


def plane(coll, name, side, half):
    """Mountpoint plane covering a whole face of a block whose half extents are half=(x, y, z)."""
    hx, hy, hz = half
    face = {
        "bottom": ((2 * hx, 2 * hy, 0), (0, 0, -hz)),
        "top": ((2 * hx, 2 * hy, 0), (0, 0, hz)),
        "front": ((2 * hx, 0, 2 * hz), (0, -hy, 0)),
        "back": ((2 * hx, 0, 2 * hz), (0, hy, 0)),
        "left": ((0, 2 * hy, 2 * hz), (hx, 0, 0)),
        "right": ((0, 2 * hy, 2 * hz), (-hx, 0, 0)),
    }[side]
    size, loc = face
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = "MP_" + side
    o.scale = tuple(s if s else 0.0 for s in size)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.object.mode_set(mode="OBJECT")
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    return o


def mountpoints(sides, half, defaults=()):
    mp = collection("MountPoints")
    for s in sides:
        o = plane(mp, "MP_" + s, s, half)
        if s in defaults:
            o["Default"] = "true"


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


def tower_base():
    """5x5x3 cells: thermal storage and turbine."""
    reset()
    m = collection("Main")
    w, h = 5 * CELL, 3 * CELL
    box(m, "Body", (w - 0.4, w - 0.4, h - 0.4), (0, 0, 0), BODY)
    box(m, "Plinth", (w, w, 0.4), (0, 0, -h / 2 + 0.2), DARK)
    box(m, "Cap", (w, w, 0.4), (0, 0, h / 2 - 0.2), DARK)
    box(m, "Turbine", (3, 1, 2), (0, -w / 2 + 0.5, -h / 2 + 1.4), DARK)
    box(m, "Collision", (w, w, h), (0, 0, 0), collision=True)
    mountpoints(["bottom", "top", "front", "back", "left", "right"], (w / 2, w / 2, h / 2), defaults=("bottom",))
    save("QST_LG_TowerBase")


def tower_segment():
    """3x3x1 cells: a piece of the tower's shaft."""
    reset()
    m = collection("Main")
    w, h = 3 * CELL, CELL
    box(m, "Core", (w - 1.2, w - 1.2, h), (0, 0, 0), BODY)
    for x in (-1, 1):
        for y in (-1, 1):
            box(m, "Post", (0.6, 0.6, h), (x * (w / 2 - 0.3), y * (w / 2 - 0.3), 0), DARK)
    box(m, "Collision", (w, w, h), (0, 0, 0), collision=True)
    mountpoints(["bottom", "top", "front", "back", "left", "right"], (w / 2, w / 2, h / 2), defaults=("bottom",))
    save("QST_LG_TowerSegment")


def receiver():
    """3x3x2 cells: the heat receiver on top of the tower; Emissive4 glows with its intake."""
    reset()
    m = collection("Main")
    w, h = 3 * CELL, 2 * CELL
    box(m, "Body", (w - 0.4, w - 0.4, h), (0, 0, 0), BODY)
    box(m, "GlowFB", (w - 1.0, w, h - 1.6), (0, 0, 0.2), GLOW)
    box(m, "GlowLR", (w, w - 1.0, h - 1.6), (0, 0, 0.2), GLOW)
    box(m, "Collision", (w, w, h), (0, 0, 0), collision=True)
    mountpoints(["bottom", "top"], (w / 2, w / 2, h / 2), defaults=("bottom",))
    save("QST_LG_SolarReceiver")


def heliostat():
    """2x2x2 cells: a ground plate, a pedestal and corner posts; the mount and mirror are subparts.
    The mirror's pivot sits at the block's centre (the origin)."""
    reset()
    m = collection("Main")
    w = 2 * CELL
    box(m, "Plate", (w, w, 0.2), (0, 0, -w / 2 + 0.1), DARK)
    box(m, "Pedestal", (0.5, 0.5, 1.9), (0, 0, -w / 2 + 0.2 + 0.95), BODY)
    for x in (-1, 1):
        for y in (-1, 1):
            box(m, "Post", (0.1, 0.1, w), (x * (w / 2 - 0.05), y * (w / 2 - 0.05), 0), DARK)
    box(m, "Collision", (w, w, 0.2), (0, 0, -w / 2 + 0.1), collision=True)
    box(m, "CollisionPedestal", (0.5, 0.5, 1.9), (0, 0, -w / 2 + 0.2 + 0.95), collision=True)
    subpart_empty(m, "Azimuth", "QST_LG_Heliostat_Azimuth", (0, 0, -0.4))
    mountpoints(["bottom"], (w / 2, w / 2, w / 2), defaults=("bottom",))
    save("QST_LG_Heliostat")

    # Azimuth mount: turns about Up; its origin is the subpart_Azimuth empty.
    reset()
    m = collection("Main")
    box(m, "Hub", (0.6, 0.6, 0.3), (0, 0, 0), BODY)
    box(m, "ArmL", (0.15, 0.3, 0.6), (0.4, 0, 0.3), BODY)
    box(m, "ArmR", (0.15, 0.3, 0.6), (-0.4, 0, 0.3), BODY)
    subpart_empty(m, "Elevation", "QST_LG_Heliostat_Mirror", (0, 0, 0.4))
    save("QST_LG_Heliostat_Azimuth")

    # Mirror: turns about the mount's X axis; reflective face towards Blender -Y (the front).
    reset()
    m = collection("Main")
    box(m, "Back", (4.5, 0.06, 4.5), (0, 0.03, 0), DARK)
    box(m, "Mirror", (4.4, 0.02, 4.4), (0, -0.01, 0), MIRROR)
    box(m, "Axle", (0.65, 0.2, 0.2), (0, 0.1, 0), BODY)
    save("QST_LG_Heliostat_Mirror")


tower_base()
tower_segment()
receiver()
heliostat()
