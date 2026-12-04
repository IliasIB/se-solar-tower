"""Lights: emissive strips, indicator lamps, floodlights and screens in a housing.

The emissive material (`Emissive` by default) glows evenly over its whole atlas (the `_add` texture's emissive
channel is flat), so UVs only pick the look of its colour map; they are mapped into the atlas's clean lower half.
The colour comes from the game (`Emissive` on functional blocks: working, off, damaged) or from a script
(`Emissive4` and others, kb/mod-scripting.md). Wall-mounted, panel convention: local XY, back at z = 0, facing +Z.
"""
import bmesh
from mathutils import Vector

from .core import DARK, DARKER, EMISSIVE, GLASS, PLASTIC, box, cyl, finish, join

CLEAN = (0.3, 0.12, 0.7, 0.4)    # u0, v0, u1, v1 in Blender UVs (v up): the even glow in the atlas's lower half
BULB = (0.86, 0.42, 0.98, 0.48)  # the bright lens spot near its right edge


def _uv_box(coll, name, size, loc, mat, rect, m=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    uv = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = rect
    half = [max(s / 2, 1e-6) for s in size]
    for f in bm.faces:
        # Each face mapped from the plane it faces most into the rectangle, so no face's UVs collapse
        # (MwmBuilder warns that a zero-size UV face makes the whole model shaderless)
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for loop in f.loops:
            co = loop.vert.co - Vector(loc)
            loop[uv].uv = (u0 + (u1 - u0) * (co[a] / half[a] + 1) / 2, v0 + (v1 - v0) * (co[b] / half[b] + 1) / 2)
    return finish(coll, name, bm, mat, uv=False, m=m)


def strip(coll, name, length, width=0.04, mat=EMISSIVE, housing=DARKER, m=None):
    """A light strip along local X: a dark housing with a glowing insert."""
    return join([box(coll, name + "Housing", (length + 0.04, width + 0.04, 0.03), (0, 0, 0.015), housing, bevel=0.008, m=m),
                 _uv_box(coll, name, (length, width, 0.01), (0, 0, 0.032), mat, CLEAN, m=m)])


def indicator(coll, name, r=0.03, mat=EMISSIVE, housing=DARK, m=None):
    """A round indicator lamp: a bezel and a glowing lens."""
    lens = _uv_box(coll, name, (r * 1.4, r * 1.4, r * 0.5), (0, 0, r * 0.45), mat, BULB, m=m)
    return join([cyl(coll, name + "Bezel", r * 1.25, r * 0.4, (0, 0, r * 0.2), mat=housing, segs=16, bevel=r * 0.1, m=m),
                 lens])


def screen(coll, name, w, h, mat=EMISSIVE, bezel=PLASTIC, m=None):
    """A flat display w x h: a bezel 2 cm thick with a glowing face set into its front."""
    return join([box(coll, name + "Bezel", (w + 0.06, h + 0.06, 0.02), (0, 0, 0.01), bezel, bevel=0.006, m=m),
                 _uv_box(coll, name, (w, h, 0.008), (0, 0, 0.022), mat, CLEAN, m=m)])


def floodlight(coll, name, r=0.12, mat=EMISSIVE, housing=DARKER, m=None):
    """A round lamp head: a housing with a glowing face behind glass."""
    return join([cyl(coll, name + "Housing", r * 1.2, r * 0.8, (0, 0, r * 0.4), mat=housing, segs=20, bevel=r * 0.1, m=m),
                 _uv_box(coll, name, (r * 1.6, r * 1.6, 0.006), (0, 0, r * 0.8 + 0.004), mat, CLEAN, m=m),
                 cyl(coll, name + "Glass", r, 0.006, (0, 0, r * 0.8 + 0.016), mat=GLASS, segs=20, m=m)])
