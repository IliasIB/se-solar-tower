"""Shared helpers for the model scripts in art/: scene, materials, UVs, primitives, collision, subparts, saving.

Imported by the per-block scripts (heliostat.py, receiver.py, ...), which Blender runs headless. Axes as
tools/mwm_build.py reads them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up.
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
GLOW = "Emissive4"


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


def cyl(coll, name, r, depth, loc, axis="Z", mat=None, segs=16, r2=None, matrix=None, rot=0.0, collision=False):
    """Cylinder (or truncated cone with top radius r2) of the given depth along axis, centred at loc; rot turns it
    about its own axis first (to put flats or corners of a coarse prism where wanted)."""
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
    if collision:
        o = _finish(coll, name, bm, None)
        rigid(o, "CYLINDER" if r2 is None else "CONVEX_HULL")
        return o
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
