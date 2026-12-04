"""Decals: motifs from the vanilla decal atlases on flat cut-out meshes just above a surface.

A decal costs a few triangles and no texture of its own (kb/model-pipeline/detailing.md#decals). The rectangles
below were measured on the atlases' alpha masks (connected regions, then named by eye; game build 26815036).
Rectangles are (x0, y0, x1, y1) in image fractions, y down from the top, as image editors show them.

Families and their materials (all three Atlas3 materials share one layout, as do the paneling ones):
  atlas3:   Atlas3_Darker (stays dark), Atlas3_Colorable (takes the paint), Atlas3_Chrome
  paneling: PanelingColorable, PanelingDarker, Decals
BANDS are tileable along u: `band` repeats them along a length.

Panel convention: a decal lies in local XY facing +Z, just above z = 0 (`offset_at`). Place it with `frame(point, normal, up)`.
"""
import math

import bmesh
from mathutils import Vector

from .core import finish

OFFSET = 0.0015        # vanilla's decals sit 1-2 mm above their surface (on blocks of a few metres)


def offset_at(reach):
    """Height above the surface for a decal reaching `reach` metres from the block's centre. The game stores
    positions as half floats scaled by floor(largest coordinate) (PositionPacker), up to about 3 mm apart near 3.7 m,
    so a fixed 1.5 mm can round away and flicker on big blocks: keep two steps."""
    w = max(1, math.floor(reach))
    return max(OFFSET, 2.0 * w * 2.0 ** -10)


def _reach(m, size):
    return (m.translation.length if m is not None else 0.0) + size

ATLAS3 = {
    "socket_large": (0.0078, 0.0098, 0.1777, 0.1797),
    "latch_panel": (0.1934, 0.0078, 0.3086, 0.1816),
    "slot_angled": (0.3262, 0.0059, 0.3633, 0.1836),
    "slot_framed": (0.3828, 0.0039, 0.4941, 0.1855),
    "hinge": (0.5020, 0.0078, 0.6211, 0.1816),
    "plate_trapezoid": (0.6504, 0.0059, 0.7324, 0.1836),
    "vent_round": (0.7539, 0.0039, 0.9336, 0.1836),
    "lever": (0.9395, 0.0020, 0.9980, 0.1836),
    "slot_pill": (0.0039, 0.1934, 0.0586, 0.3086),
    "lug_hex": (0.0859, 0.1934, 0.1641, 0.3086),
    "plate_small": (0.1777, 0.1895, 0.2480, 0.3125),
    "cap_cross": (0.2559, 0.1914, 0.3711, 0.3086),
    "socket": (0.3770, 0.1895, 0.4980, 0.3105),
    "jacks": (0.5078, 0.1895, 0.5547, 0.3105),
    "pill": (0.5703, 0.1895, 0.6172, 0.3105),
    "handle_bar": (0.6230, 0.2031, 0.7520, 0.3027),
    "plate_6_bolts": (0.7559, 0.1914, 0.9316, 0.3086),
    "button": (0.9395, 0.1895, 1.0000, 0.2480),
    "notch": (0.9473, 0.2520, 1.0000, 0.3125),
    "slot_long": (0.0039, 0.3184, 0.0586, 0.5566),
    "panel_x": (0.0703, 0.3184, 0.3047, 0.5566),
    "strip_tall": (0.3164, 0.3145, 0.3730, 0.5605),
    "vent_panel": (0.3809, 0.3184, 0.6191, 0.5566),
    "strip_ribbed": (0.6289, 0.3164, 0.6836, 0.5586),
    "vent_slats": (0.6914, 0.3164, 0.8086, 0.5586),
    "strip_window": (0.8184, 0.3164, 0.8711, 0.5586),
    "pill_tall": (0.8828, 0.3145, 0.9316, 0.4355),
    "toggle": (0.9434, 0.3164, 0.9961, 0.4336),
    "recess_round": (0.8809, 0.5059, 0.9941, 0.6191),
    "gusset_vent": (0.0020, 0.5645, 0.1855, 0.7480),
    "hatch_square": (0.1914, 0.5664, 0.3711, 0.7461),
    "cover_hinged": (0.3789, 0.5684, 0.4961, 0.7441),
    "hatch_handle": (0.5039, 0.5664, 0.6211, 0.7480),
    "control_box": (0.6250, 0.5664, 0.7520, 0.7461),
    "plate_4_bolts": (0.7637, 0.5684, 0.8613, 0.7461),
    "recess_square": (0.8867, 0.6367, 0.9883, 0.7383),
    "strip_long": (0.0078, 0.7520, 0.4922, 0.8125),
    "perforated_small": (0.5039, 0.7539, 0.6211, 0.8711),
    "slot_wide": (0.6270, 0.7520, 0.8730, 0.8730),
    "slot_tall": (0.8848, 0.7578, 0.9902, 0.9941),
    "plate_2_bolts": (0.0078, 0.8223, 0.1172, 0.9922),
    "slot_narrow": (0.1445, 0.8203, 0.2227, 0.9941),
    "perforated": (0.2617, 0.8184, 0.3633, 0.9941),
}

_P = 1024.0
PANELING = {k: (a / _P, b / _P, c / _P, d / _P) for k, (a, b, c, d) in {
    "pill_round": (680, 12, 728, 114),
    "pill_square": (680, 130, 730, 224),
    "bar_short": (752, 22, 914, 42),
    "plate_rounded": (934, 18, 1020, 174),
    "frame_outline": (514, 166, 670, 382),
    "ring": (321, 319, 414, 417),
    "danger_high_voltage": (0, 320, 320, 543),
    "hazard_electric": (4, 548, 189, 704),
    "gauge": (192, 544, 352, 704),
    "chevron_3": (662, 395, 715, 448),
    "chevron_2": (662, 472, 715, 525),
    "chevron_1": (663, 550, 715, 602),
    "slot_grid": (736, 192, 1024, 484),
    "medical": (796, 478, 1024, 704),
}.items()}

# Tileable bands of the paneling atlas: (y0, y1) as image fractions; u runs over the whole width.
BANDS = {k: (a / _P, b / _P) for k, (a, b) in {
    "line_a": (708, 722),
    "rivets_a": (730, 743),
    "line_b": (748, 764),
    "line_c": (772, 786),
    "rivets_b": (794, 807),
    "line_d": (812, 828),
    "weld": (846, 882),
    "scratches": (907, 944),
    "line_e": (968, 978),
    "line_f": (1000, 1016),
}.items()}

FAMILY_MATERIAL = {"atlas3": "Atlas3_Darker", "paneling": "PanelingColorable"}


def motif(name):
    """(family, rect) of a named motif."""
    if name in ATLAS3:
        return "atlas3", ATLAS3[name]
    if name in PANELING:
        return "paneling", PANELING[name]
    raise KeyError(f"unknown decal motif {name!r}; known: {sorted(ATLAS3) + sorted(PANELING)}")


def aspect(name):
    """Width / height of a motif, for sizing it without distortion (the atlases are square)."""
    _, (x0, y0, x1, y1) = motif(name)
    return (x1 - x0) / (y1 - y0)


def _grid(coll, name, mat, w, h, rect, nu=1, nv=1, place=None, m=None):
    """A w x h grid in local XY (just above z = 0) mapped onto rect; place(x, y) may bend it onto a surface."""
    off = offset_at(_reach(m, max(w, h) / 2))
    x0, y0, x1, y1 = rect
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    vs = {}
    for i in range(nu + 1):
        for j in range(nv + 1):
            x, y = -w / 2 + w * i / nu, -h / 2 + h * j / nv
            vs[i, j] = bm.verts.new(place(x, y) if place else (x, y, off))
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
            for loop, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                # Blender's v points up the image; rect's y points down
                loop[uv].uv = (x0 + (x1 - x0) * a / nu, 1.0 - (y1 - (y1 - y0) * b / nv))
    return finish(coll, name, bm, mat, uv=False, sharp=89.0, m=m)


def decal(coll, name, which, width=None, height=None, mat=None, m=None):
    """A flat decal of motif `which`, centred on the origin; give width or height (the other follows the motif's
    aspect) or both. mat defaults to the family's dark or colorable material."""
    fam, rect = motif(which)
    if width is None and height is None:
        raise ValueError("decal needs width or height")
    width = width if width is not None else height * aspect(which)
    height = height if height is not None else width / aspect(which)
    return _grid(coll, name, mat or FAMILY_MATERIAL[fam], width, height, rect, m=m)


def decal_on_cylinder(coll, name, which, radius, angle, z, height, mat=None, nu=8, m=None):
    """A decal wrapped round a cylinder of `radius` about local Z, centred at `angle` (radians from +X) and
    height z; its width follows the motif's aspect."""
    fam, rect = motif(which)
    w = height * aspect(which)
    r = radius + offset_at(_reach(m, radius + height))

    def place(x, y):
        a = angle + x / radius
        return (r * math.cos(a), r * math.sin(a), z + y)
    return _grid(coll, name, mat or FAMILY_MATERIAL[fam], w, height, rect, nu=max(1, nu), place=place, m=m)


def band(coll, name, which, length, width, mat="PanelingColorable", m=None):
    """A tileable paneling band along local X (seam lines, rivet rows, weld beads), repeated along length without
    stretching."""
    y0, y1 = BANDS[which]
    repeat = width * (1.0 / (y1 - y0))           # metres of length per repeat of the full atlas width
    n = max(1, round(length / repeat * 4))       # split so each face spans at most a quarter repeat
    x0 = 0.0
    x1 = length / repeat
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    off = offset_at(_reach(m, length / 2))
    rows = [[bm.verts.new((-length / 2 + length * i / n, s * width / 2, off)) for i in range(n + 1)] for s in (-1, 1)]
    for i in range(n):
        f = bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        us = (x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n)
        for loop, (u, v) in zip(f.loops, ((us[0], 1 - y1), (us[1], 1 - y1), (us[1], 1 - y0), (us[0], 1 - y0))):
            loop[uv].uv = (u, v)
    return finish(coll, name, bm, mat, uv=False, sharp=89.0, m=m)
