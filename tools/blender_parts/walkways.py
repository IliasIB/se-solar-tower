"""Walkways: grating floors, railings, stairs, ladders. They give a block its scale (a player is 1.8 m tall).

`Grating` is an ALPHA_MASKED vanilla material: its holes come from the texture, so a grating floor is one thin
slab whose UVs repeat the texture (`tile` metres per repeat).
"""
import math

import bmesh
from mathutils import Vector

from .core import DARKER, GRATING, PAINT, YELLOW, T, box, finish, frame, join, rod


def grating(coll, name, w, d, tile=0.5, frame_mat=DARKER, m=None):
    """A grating floor w x d centred on the origin, top at z = 0: a 3 cm grating slab in a frame of edge bars."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((w - 0.05, d - 0.05, 0.03)), verts=bm.verts)   # its sides end inside the bars
    bmesh.ops.translate(bm, vec=Vector((0, 0, -0.015)), verts=bm.verts)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            loop[uv].uv = (co.x / tile, co.y / tile) if abs(f.normal.z) > 0.5 else (co.x / tile + co.y / tile, co.z / tile)
    parts = [finish(coll, name, bm, GRATING, uv=False, m=m)]
    for k, (x, y, sx, sy) in enumerate(((0, d / 2, w, 0.05), (0, -d / 2, w, 0.05), (w / 2, 0, 0.05, d - 0.1), (-w / 2, 0, 0.05, d - 0.1))):
        # 5 mm proud of the grating, so their tops never share its plane
        parts.append(box(coll, f"{name}Edge{k}", (sx, sy, 0.065), (x, y, -0.0275), frame_mat, bevel=0.008, m=m))
    return join(parts)


def railing(coll, name, points, height=1.0, post_every=1.2, r=0.025, mat=YELLOW, post_mat=DARKER, m=None):
    """A railing along the polyline points (on the floor): posts, a hand rail and a knee rail."""
    pts = [Vector(p) for p in points]
    parts = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        n = max(1, math.ceil((b - a).length / post_every))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            p = a.lerp(b, k / n)
            parts.append(rod(coll, f"{name}Post{i}_{k}", p, p + Vector((0, 0, height)), r * 1.2, post_mat, segs=8, m=m))
        for h, rr in ((height, r), (height * 0.5, r * 0.8)):
            parts.append(rod(coll, f"{name}Rail{i}_{h:.2f}", a + Vector((0, 0, h)), b + Vector((0, 0, h)), rr, mat,
                             segs=8, m=m))
    return join(parts)


def stairs(coll, name, bottom, top, width=0.9, step=0.25, mat=DARKER, rails=True, m=None):
    """A straight stair from point bottom (floor at the foot, centre of the width) to top (the landing), rising
    along its run: grating treads on two stringers, a railing on both sides."""
    a, b = Vector(bottom), Vector(top)
    run = Vector((b.x - a.x, b.y - a.y, 0))
    rise = b.z - a.z
    n = max(2, round(rise / step))
    f = frame(a, Vector((0, 0, 1)), y=run)      # local +Y = along the run, +Z = up
    if m is not None:
        f = m @ f
    L = run.length
    parts = []
    for s in (-1, 1):
        parts.append(rod(coll, f"{name}Stringer{s}", (s * width / 2, 0, 0), (s * width / 2, L, rise), 0.04, mat,
                         segs=6, m=f))
    for k in range(1, n):
        y, z = L * k / n, rise * k / n
        parts.append(grating(coll, f"{name}Tread{k}", width - 0.08, min(0.28, L / n * 1.1), m=f @ T(0, y, z)))
    if rails:
        for s in (-1, 1):
            parts.append(rod(coll, f"{name}Rail{s}", (s * width / 2, 0, 0.95), (s * width / 2, L, rise + 0.95), 0.025,
                             YELLOW, segs=8, m=f))
            for k in (0, n // 2, n):
                y, z = L * k / n, rise * k / n
                parts.append(rod(coll, f"{name}RailPost{s}{k}", (s * width / 2, y, z), (s * width / 2, y, z + 0.95),
                                 0.025, mat, segs=6, m=f))
    return join(parts)


def ladder(coll, name, bottom, top, width=0.45, rung=0.3, wall=None, mat=DARKER, m=None):
    """A vertical ladder from bottom to top (points at its centre line); wall (optional) = direction to the wall,
    for the stand-off brackets."""
    a, b = Vector(bottom), Vector(top)
    h = (b - a).length
    f = frame(a, b - a, y=wall)       # local +Z = up the ladder, +Y towards the wall
    if m is not None:
        f = m @ f
    parts = [rod(coll, f"{name}Side{s}", (s * width / 2, 0, 0), (s * width / 2, 0, h), 0.025, mat, segs=8, m=f)
             for s in (-1, 1)]
    for k in range(1, int(h / rung) + 1):
        z = k * rung
        if z < h - 0.05:
            parts.append(rod(coll, f"{name}Rung{k}", (-width / 2, 0, z), (width / 2, 0, z), 0.018, PAINT, segs=6, m=f))
    if wall is not None:
        for k, z in enumerate((0.3, h - 0.3)):
            for s in (-1, 1):
                parts.append(rod(coll, f"{name}Standoff{k}{s}", (s * width / 2, 0, z), (s * width / 2, 0.18, z), 0.02,
                                 mat, segs=6, m=f))
    return join(parts)
