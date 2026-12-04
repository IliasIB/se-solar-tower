"""Core of the parts library: scene, materials, UVs, shading, primitives, collision, placement, saving.

Runs inside Blender (bpy, bmesh, mathutils). Axes as tools/mwm_build.py reads them: 1 unit = 1 m, Blender -Y = block
Front, +X = Left, +Z = Up.

Every part function takes a collection, a name, its own size parameters and an optional `m` (a 4x4 Matrix applied
last, to put the part where it belongs; see `frame`). Parts are built in their own local axes, documented on each.

Shading: every mesh gets custom normals weighted by face area, split where faces meet at more than `SHARP` degrees.
Flat faces stay flat and bevels round off the edges between them, the way vanilla models are shaded
(kb/model-pipeline/detailing.md).
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

# Vanilla materials (Mod SDK library). Colorable = takes the block's paint colour.
PAINT = "PaintedMetal_Colorable"
DARK = "PaintedMetal_VeryDark"
DARKER = "PaintedMetal_Darker"
YELLOW = "PaintedMetal_Yellow"
STEEL = "Metal_Dull"
SHINY = "Metal_Shiny"
CHROME = "Chrome"
MIRROR = CHROME
RUBBER = "Rubber"
PLASTIC = "BlackMattePlastic"
GRATING = "Grating"            # ALPHA_MASKED: see walkways.grating
GLASS = "GlassOutside"
EMISSIVE = "Emissive"          # the game sets its colour on functional blocks (working, off, damaged)
GLOW = "Emissive4"             # free for scripts: SetEmissiveParts("Emissive4", ...)

UV_METRES = 1.25               # metres of surface per UV unit on tiling materials
SHARP = 50.0                   # degrees: faces meeting at more than this get a hard edge
BEVEL = 0.03                   # default edge bevel of boxes, metres
MIN_SPACING = 0.004            # closest two vertices may be: the game packs positions in steps of up to ~3 mm near
                               # 3.7 m from the centre, and corners closer than that collapse (MwmBuilder: degenerate);
                               # farther out the step grows (depth_step), so parts there use spacing_at


def bevel_segments(offset, spacing=MIN_SPACING):
    """Segments for a bevel of this size, or 0 for none, so its vertices stay `spacing` apart."""
    if offset < spacing:
        return 0
    return 2 if offset >= 2 * spacing else 1


def depth_step(position):
    """Largest step between stored positions near `position` (PositionPacker: w = floor(largest |coordinate|), the
    coordinates divided by w as half floats, whose step is 2^-10 between 1 and 2)."""
    w = max(1, min(2048, math.floor(max(abs(c) for c in position))))
    return w * 2.0 ** -10


def spacing_at(points, m=None):
    """Closest two vertices may be anywhere among these points (after m): MIN_SPACING, or a little more than the
    stored-position step where the farthest of them lies."""
    mm = _m(m)
    reach = max((max(abs(c) for c in mm @ Vector(p)) for p in points), default=0.0)
    return max(MIN_SPACING, 1.05 * depth_step((reach, 0, 0)))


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


def save(name, folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("wrote", path)
    return path


# ---------------------------------------------------------------- placement

def frame(origin=(0, 0, 0), z=(0, 0, 1), y=None):
    """Matrix putting a part's local axes at origin with local +Z along z and local +Y as close to y as possible
    (default: world Up, or world Back when z is vertical)."""
    zv = Vector(z).normalized()
    if y is None:
        y = (0, 0, 1) if abs(zv.z) < 0.9 else (0, 1, 0)
    yv = Vector(y)
    xv = yv.cross(zv)
    if xv.length < 1e-6:
        xv = Vector((1, 0, 0)).cross(zv) if abs(zv.x) < 0.9 else Vector((0, 1, 0)).cross(zv)
    xv.normalize()
    yv = zv.cross(xv)
    m = Matrix((xv, yv, zv)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def R(angle, axis="Z"):
    return Matrix.Rotation(angle, 4, axis)


def _m(m):
    return Matrix.Identity(4) if m is None else m


# ---------------------------------------------------------------- mesh finishing

def box_uv(bm, scale=UV_METRES):
    """Box projection: each face mapped on the plane it faces most. MwmBuilder refuses meshes without UVs.
    The faces mapped from each plane are then moved by whole units to centre on zero: tiling textures look the same,
    and the half floats the game stores UVs in (finest near zero) keep small faces far from the block's centre from
    collapsing to zero size."""
    uv = bm.loops.layers.uv.verify()
    groups = ([], [], [])
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        u, v = [(1, 2), (0, 2), (0, 1)][a]
        for loop in f.loops:
            co = loop.vert.co
            loop[uv].uv = (co[u] / scale, co[v] / scale)
            groups[a].append(loop)
    for loops in groups:
        if not loops:
            continue
        us, vs = [loop[uv].uv.x for loop in loops], [loop[uv].uv.y for loop in loops]
        du, dv = round((min(us) + max(us)) / 2), round((min(vs) + max(vs)) / 2)
        for loop in loops:
            loop[uv].uv = (loop[uv].uv.x - du, loop[uv].uv.y - dv)


def weighted_normals(me, sharp=SHARP):
    """Custom normals: per corner, the area-weighted mean of the normals of the faces round its vertex that are
    within `sharp` degrees of the corner's own face."""
    me.update()
    limit = math.cos(math.radians(sharp))
    faces_of = [[] for _ in me.vertices]
    for p in me.polygons:
        for v in p.vertices:
            faces_of[v].append(p.index)
    normals = [None] * len(me.loops)
    polys = me.polygons
    for p in polys:
        pn = p.normal
        for li in p.loop_indices:
            v = me.loops[li].vertex_index
            acc = Vector()
            for fi in faces_of[v]:
                q = polys[fi]
                if q.normal.dot(pn) >= limit:
                    acc += q.normal * q.area
            normals[li] = (acc.normalized() if acc.length > 1e-12 else pn).copy()
    for p in polys:
        p.use_smooth = True
    me.normals_split_custom_set(normals)


def finish(coll, name, bm, mat, uv=True, sharp=SHARP, m=None):
    """Turn a bmesh (in local axes) into an object: transformed by m, UVs, weighted normals, material."""
    if m is not None:
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    if uv:
        # Triangles first: a non-flat polygon (where bevels meet) can face one way while a triangle of it faces another,
        # and the box projection then gives that triangle zero-area UVs
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.normal_update()
    if uv:
        box_uv(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if mat:
        me.materials.append(material(mat))
        weighted_normals(me, sharp)
    return o


def rigid(o, shape):
    """Make o a collision shape for mwm_build (BOX, CYLINDER, CONVEX_HULL...)."""
    o.data.materials.clear()
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    o.rigid_body.collision_shape = shape
    o.select_set(False)
    return o


def subpart_empty(coll, name, file, loc):
    e = bpy.data.objects.new("subpart_" + name, None)
    e.location = loc
    e.empty_display_size = 0.5
    e["file"] = file
    coll.objects.link(e)
    return e


# ---------------------------------------------------------------- primitives

def box(coll, name, size, loc=(0, 0, 0), mat=None, bevel=0.0, segs=None, matrix=None, collision=False, m=None):
    """Box of size (x, y, z) centred at loc. bevel rounds its edges (segs segments: default 2, 1 for tiny bevels);
    matrix and m are applied after (both accepted: matrix is the older name)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    off = min(bevel, min(size) / 2.5)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    sp = spacing_at([v.co for v in bm.verts], _m(m) @ _m(matrix)) if off > 0 else MIN_SPACING
    if off > 0 and not collision and bevel_segments(off, sp):
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=off, segments=min(segs or 2, bevel_segments(off, sp)),
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    o = finish(coll, name, bm, None if collision else mat, m=_m(m) @ _m(matrix))
    if collision:
        rigid(o, "BOX")
    return o


def cyl(coll, name, r, depth, loc=(0, 0, 0), axis="Z", mat=None, segs=16, r2=None, matrix=None, rot=0.0,
        collision=False, bevel=0.0, m=None):
    """Cylinder (or truncated cone with top radius r2) of the given depth along axis, centred at loc; rot turns it
    about its own axis first; bevel rounds the rims."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    sp = MIN_SPACING
    if bevel > 0:
        # Where the rims end up: the bounding box of the cylinder, turned and moved as below
        big = max(r, r if r2 is None else r2)
        corners = [Vector((x, y, z)) for x in (-big, big) for y in (-big, big) for z in (-depth / 2, depth / 2)]
        turn = {"X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(math.pi / 2, 4, "X")}.get(axis, Matrix())
        sp = spacing_at(corners, _m(m) @ _m(matrix) @ Matrix.Translation(Vector(loc)) @ turn)
    if bevel > 0 and not collision and bevel_segments(bevel, sp):
        rims = [e for e in bm.edges if all(abs(abs(v.co.z) - depth / 2) < 1e-6 for v in e.verts)
                and len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.9]
        bmesh.ops.bevel(bm, geom=rims, offset=bevel, segments=bevel_segments(bevel, sp), profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    if rot:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot, 3, "Z"))
    if axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    elif axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    if collision:
        o = finish(coll, name, bm, None, m=_m(m) @ _m(matrix))
        return rigid(o, "CYLINDER" if r2 is None else "CONVEX_HULL")
    return finish(coll, name, bm, mat, m=_m(m) @ _m(matrix))


def rod(coll, name, a, b, r, mat, segs=8, matrix=None, m=None):
    """Round bar from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r,
                          depth=d.length)
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    bmesh.ops.translate(bm, vec=(a + b) / 2, verts=bm.verts)
    return finish(coll, name, bm, mat, m=_m(m) @ _m(matrix))


def prism(coll, name, outline, depth, mat, bevel=0.0, m=None):
    """A flat outline (list of (x, y), counter-clockwise) extruded from z = 0 to z = depth, edges bevelled."""
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, 0)) for x, y in outline]
    top = [bm.verts.new((x, y, depth)) for x, y in outline]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    if bevel > 0:
        # Capped so the bevels at both ends of an edge never meet (MwmBuilder reports what is left as degenerate)
        shortest = min(math.dist(outline[i], outline[(i + 1) % n]) for i in range(n))
        bevel = min(bevel, depth / 2.5, shortest / 3)
        sp = spacing_at([v.co for v in bm.verts], m)
        if bevel_segments(bevel, sp):
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segments(bevel, sp), profile=0.5,
                            affect="EDGES", clamp_overlap=True)
    # Caps may be concave (notched outlines): triangulate them here rather than leave it to the importer, then flip
    # edges so no triangle joins three vertices on one straight edge (a zero-area face)
    tris = bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])["faces"]
    inner = list({e for f in tris for e in f.edges if all(g in tris for g in e.link_faces)})
    if inner:
        bmesh.ops.beautify_fill(bm, faces=tris, edges=inner)
    return finish(coll, name, bm, mat, m=m)


def chamfer_outline(w, h, c):
    """Rectangle w x h centred on the origin with its corners cut by c (an octagon when c > 0)."""
    x, y = w / 2, h / 2
    c = min(c, x, y)
    if c <= 0:
        return [(-x, -y), (x, -y), (x, y), (-x, y)]
    return [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]


def ring(coll, name, r_out, r_in, depth, mat, segs=24, m=None):
    """A washer: annulus of the given depth along local Z, centred on the origin."""
    bm = bmesh.new()
    rings = []
    for z in (-depth / 2, depth / 2):
        for r in (r_out, r_in):
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z))
                          for k in range(segs)])
    ob, ib, ot, it = rings
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new((ob[k], ob[j], ot[j], ot[k]))       # outside
        bm.faces.new((ib[j], ib[k], it[k], it[j]))       # inside
        bm.faces.new((ot[k], ot[j], it[j], it[k]))       # top
        bm.faces.new((ib[k], ib[j], ob[j], ob[k]))       # bottom
    return finish(coll, name, bm, mat, m=m)


def sweep(coll, name, path, r, mat, segs=12, caps=True, closed=False, m=None):
    """A tube of radius r along a polyline path (list of points), with rotation-minimising frames so it does not
    twist. Dense paths (see pipes.centreline) give smooth bends."""
    pts = [Vector(p) for p in path]
    n = len(pts)
    tang = []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tang.append((b - a).normalized())
    t0 = tang[0]
    u = t0.cross(Vector((0, 0, 1)))
    if u.length < 1e-3:
        u = t0.cross(Vector((1, 0, 0)))
    u.normalize()
    bm = bmesh.new()
    loops = []
    for i in range(n):
        if i:
            # Parallel transport of u from the previous tangent to this one
            q = tang[i - 1].rotation_difference(tang[i])
            u = (q @ u).normalized()
        v = tang[i].cross(u)
        loops.append([bm.verts.new(pts[i] + r * (math.cos(2 * math.pi * k / segs) * u + math.sin(2 * math.pi * k / segs) * v))
                      for k in range(segs)])
    for i in range(n - 1 + (1 if closed else 0)):
        a, b = loops[i], loops[(i + 1) % n]
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((a[k], a[j], b[j], b[k]))
    if caps and not closed:
        bm.faces.new(list(reversed(loops[0])))
        bm.faces.new(loops[-1])
    return finish(coll, name, bm, mat, m=m)


def join(objs, name=None):
    """Join objects (same collection) into the first one; returns it. Keeps materials and custom normals."""
    objs = [o for o in objs if o is not None]
    if len(objs) < 2:
        return objs[0] if objs else None
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, object=objs[0]):
        bpy.ops.object.join()
    if name:
        objs[0].name = name
        objs[0].data.name = name
    return objs[0]
