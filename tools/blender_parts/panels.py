"""Panels and frames: chamfered plates, panel grids with seams, recessed inset panels, chamfered frame beams.

A panel's local axes: it lies in the XY plane, its back at z = 0, its face towards +Z. Put it on a wall with
`frame(point_on_wall, wall_normal)`.
"""
from mathutils import Vector

import bmesh

from .core import DARK, DARKER, PAINT, T, bevel_segments, box, chamfer_outline, finish, frame, join, prism, spacing_at


def plate(coll, name, w, h, t=0.05, chamfer=0.0, bevel=0.012, mat=PAINT, m=None):
    """A plate w x h, t thick, corners cut by chamfer, edges rounded by bevel."""
    return prism(coll, name, chamfer_outline(w, h, chamfer), t, mat, bevel=bevel, m=m)


def panel_grid(coll, name, w, h, cols, rows, t=0.05, gap=0.02, chamfer=0.03, bevel=0.01, mat=PAINT,
               backing=DARKER, depth=None, m=None):
    """A wall section w x h covered by cols x rows plates with seams `gap` wide. A dark backing behind the gaps,
    so the seams read as grooves; depth = how far the backing is set back (default t)."""
    pw, ph = (w - gap * (cols + 1)) / cols, (h - gap * (rows + 1)) / rows
    parts = []
    depth = t if depth is None else depth
    if backing:
        # Behind the plates (z < 0), so no face of it lies on a plate's back
        parts.append(box(coll, name + "Back", (w, h, 0.01), (0, 0, -0.005), backing, m=m))
    for i in range(cols):
        for j in range(rows):
            x = -w / 2 + gap + pw / 2 + i * (pw + gap)
            y = -h / 2 + gap + ph / 2 + j * (ph + gap)
            parts.append(plate(coll, f"{name}{i}{j}", pw, ph, depth, chamfer, bevel, mat,
                               m=(m or T()) @ T(x, y, 0.0)))
    return join(parts)


def inset_panel(coll, name, w, h, t=0.08, border=0.08, recess=0.03, chamfer=0.06, mat=PAINT, inner=DARKER, m=None):
    """A raised frame w x h with a recessed plate inside (an access panel or a framed opening)."""
    mm = m or T()
    # Both outlines need the same corners so their vertices pair up: four, or eight with a real chamfer on both
    # (a tiny stand-in chamfer would leave edges that collapse in the game's half-precision positions)
    outer = chamfer_outline(w, h, chamfer)
    hole = chamfer_outline(w - 2 * border, h - 2 * border, max(chamfer - border * 0.6, 0.01) if chamfer > 0 else 0)
    fr = _frame_prism(coll, name, outer, hole, t, mat, mm, bevel=min(0.01, t / 3, border / 3))
    # Exactly the opening's size: a larger plate's back would lie on the frame's back
    back = plate(coll, name + "Inner", w - 2 * border, h - 2 * border, t - recess,
                 max(chamfer - border * 0.6, 0.01) if chamfer > 0 else 0, 0.006, inner, m=mm)
    return join([fr, back])


def _frame_prism(coll, name, outer, hole, t, mat, m, bevel=0.01):
    """An outline with a hole, extruded 0..t (a picture frame). Both outlines need the same vertex count."""
    bm = bmesh.new()
    ob = [bm.verts.new((x, y, 0)) for x, y in outer]
    ot = [bm.verts.new((x, y, t)) for x, y in outer]
    ib = [bm.verts.new((x, y, 0)) for x, y in hole]
    it = [bm.verts.new((x, y, t)) for x, y in hole]
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ib[j], ib[i], it[i], it[j]))
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ib[i], ib[j], ob[j], ob[i]))
    rims = [bm.edges.get((loop[i], loop[(i + 1) % n])) for loop in (ot, it) for i in range(n)]
    sp = spacing_at([v.co for v in bm.verts], m)
    if bevel_segments(bevel, sp):
        bmesh.ops.bevel(bm, geom=[e for e in rims if e],
                    offset=bevel, segments=bevel_segments(bevel, sp), profile=0.5, affect="EDGES", clamp_overlap=True)
    return finish(coll, name, bm, mat, m=m)


def beam(coll, name, a, b, size=0.3, chamfer=None, mat=PAINT, groove=True, groove_mat=DARK, up=None, m=None):
    """A chamfered square beam from a to b (size x size), with a dark groove down two opposite faces."""
    a, b = Vector(a), Vector(b)
    d = b - a
    c = size * 0.18 if chamfer is None else chamfer
    f = frame(a, d, y=up)
    if m is not None:
        f = m @ f
    # The outline lies in local XY, extruded along +Z = the beam's direction. The grooves are notches in the outline
    # (a strip laid on the face would sit too close to it: positions are stored at about 2 mm precision near a big
    # block's edge, and two surfaces that close flicker), with a dark strip lying in the bottom of each.
    outline = chamfer_outline(size, size, c)
    # Groove depth: 12 mm, or three stored-position steps where the beam reaches far from the block's centre
    sp = spacing_at([(x, y, z) for x in (-size, size) for y in (-size, size) for z in (0, d.length)], f)
    gw, gd = size * 0.22, max(0.012, 3 * sp)
    if groove:
        x = size / 2
        right = [(x, -gw / 2), (x - gd, -gw / 2), (x - gd, gw / 2), (x, gw / 2)]
        left = [(-x, gw / 2), (-x + gd, gw / 2), (-x + gd, -gw / 2), (-x, -gw / 2)]
        outline = outline[:3] + right + outline[3:7] + left + outline[7:]
    parts = [prism(coll, name, outline, d.length, mat, bevel=0.008, m=f)]
    if groove:
        for s in (-1, 1):
            # Two thirds of the notch's depth: its face clear of the notch's bottom by more than a stored-position step
            parts.append(box(coll, f"{name}Groove{s}", (gd * 2 / 3, gw - 0.008, d.length - 0.02),
                             (s * (size / 2 - gd + gd / 3), 0, d.length / 2), groove_mat, m=f))
    return join(parts)


def gusset(coll, name, leg, t=0.03, mat=DARKER, m=None):
    """A triangular corner plate with legs `leg` along local +X and +Y, thickness along Z, its corner cut."""
    c = leg * 0.12
    outline = [(0, 0), (leg, 0), (leg, c), (c, leg), (0, leg)]
    return prism(coll, name, outline, t, mat, bevel=0.006, m=m)
