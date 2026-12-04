"""Mechanical detail: cooling fins, vent slots, hatches, handles, cabinets, bolt rows.

Wall-mounted parts use the panel convention: they lie in local XY with their back at z = 0, facing +Z.
"""
import math

from mathutils import Vector

from .core import DARK, DARKER, PAINT, STEEL, YELLOW, T, R, box, cyl, join, rod, spacing_at
from .panels import inset_panel, plate
from .pipes import pipe


def fins_radial(coll, name, r_in, r_out, height, count=16, t=0.04, mat=DARKER, m=None):
    """Radial cooling fins round local Z, from r_in to r_out, standing on z = 0 (round a drum or a motor)."""
    parts = []
    for k in range(count):
        a = 2 * math.pi * k / count
        parts.append(box(coll, f"{name}{k}", (r_out - r_in, t, height), ((r_in + r_out) / 2, 0, height / 2), mat,
                         bevel=min(0.01, t / 3), m=(m or T()) @ R(a)))
    return join(parts)


def fins_linear(coll, name, w, h, count, depth=0.06, t=0.025, mat=DARKER, m=None):
    """Parallel fins across a wall section w x h (fins run along local Y), standing out depth from z = 0."""
    parts = []
    for k in range(count):
        x = -w / 2 + (k + 0.5) * w / count
        parts.append(box(coll, f"{name}{k}", (t, h, depth), (x, 0, depth / 2), mat, bevel=min(0.008, t / 3), m=m))
    return join(parts)


def vent(coll, name, w, h, slats=None, t=0.06, mat=PAINT, slat_mat=DARK, m=None):
    """A framed vent: a raised frame, a dark recess, angled slats across it (along local X)."""
    mm = m or T()
    parts = [inset_panel(coll, name, w, h, t=t, border=min(0.06, h / 6), recess=t * 0.8, chamfer=0.03, mat=mat,
                         inner=DARK, m=mm)]
    slats = slats or max(2, int((h - 0.12) / 0.07))
    inner_h = h - 2 * min(0.06, h / 6)
    # 12 mm thick, thicker far from the block's centre, so the turned slat's corners stay apart in stored positions
    st = max(0.012, 2 * spacing_at([(x, y, 0) for x in (-w / 2, w / 2) for y in (-h / 2, h / 2)], mm))
    for k in range(slats):
        y = -inner_h / 2 + (k + 0.5) * inner_h / slats
        parts.append(box(coll, f"{name}Slat{k}", (w - 2 * min(0.06, h / 6) - 0.01, inner_h / slats * 0.9, st),
                         (0, 0, 0), slat_mat, m=mm @ T(0, y, t * 0.5) @ R(math.radians(35), "X")))
    return join(parts)


def handle(coll, name, length=0.3, r=0.015, stand=0.05, mat=YELLOW, m=None):
    """A grab handle along local X: a bar on two posts standing out `stand` from z = 0."""
    mm = m or T()
    x = length / 2
    return pipe(coll, name, [(-x, 0, 0), (-x, 0, stand), (x, 0, stand), (x, 0, 0)], r, mat, bend_r=stand * 0.5,
                segs=8, steps=4, m=mm)


def hatch(coll, name, w, h, mat=PAINT, frame_mat=YELLOW, m=None):
    """A maintenance hatch: a yellow frame, a recessed door with a seam, a handle and two hinges."""
    mm = m or T()
    parts = [inset_panel(coll, name, w, h, t=0.06, border=0.06, recess=0.025, chamfer=0.07, mat=frame_mat,
                         inner=mat, m=mm)]
    parts.append(handle(coll, name + "Handle", min(0.25, w * 0.4), mat=DARK, m=mm @ T(w * 0.25, 0, 0.035) @ R(math.pi / 2)))
    for s in (-1, 1):
        parts.append(cyl(coll, f"{name}Hinge{s}", 0.025, 0.12, (-w / 2 + 0.03, s * h * 0.3, 0.07), axis="Y",
                         mat=DARK, segs=10, m=mm))
    return join(parts)


def cabinet(coll, name, w, h, d, mat=DARKER, door=PAINT, m=None):
    """A free-standing control cabinet w x d footprint, h tall, standing on z = 0, its door facing local -Y,
    with a plinth, a door seam, a handle and a vent."""
    mm = m or T()
    parts = [box(coll, name, (w, d, h - 0.08), (0, 0, 0.08 + (h - 0.08) / 2), mat, bevel=0.02, m=mm),
             box(coll, name + "Plinth", (w - 0.04, d - 0.04, 0.08), (0, 0, 0.04), DARK, bevel=0.01, m=mm)]
    face = mm @ T(0, -d / 2, 0.08 + (h - 0.08) / 2) @ R(math.pi / 2, "X")   # door plane, facing -Y
    parts.append(plate(coll, name + "Door", w - 0.08, h - 0.2, 0.02, 0.03, 0.006, door, m=face))
    parts.append(handle(coll, name + "Handle", 0.18, 0.01, 0.035, YELLOW, m=face @ T(w / 2 - 0.12, 0, 0.02) @ R(math.pi / 2)))
    parts.append(vent(coll, name + "Vent", w * 0.5, 0.16, 3, 0.03, door, m=face @ T(0, -(h - 0.2) / 2 + 0.16, 0.02)))
    return join(parts)


def bolts(coll, name, points, r=0.012, mat=STEEL, m=None):
    """Hex bolt heads on z = 0 at the given (x, y) points."""
    return join([cyl(coll, f"{name}{k}", r, r * 0.9, (x, y, r * 0.45), mat=mat, segs=6, m=m)
                 for k, (x, y) in enumerate(points)])


def bolt_row(coll, name, length, n, r=0.012, mat=STEEL, m=None):
    """n bolt heads evenly along local X over length."""
    return bolts(coll, name, [(-length / 2 + (k + 0.5) * length / n, 0) for k in range(n)], r, mat, m)


def piston(coll, name, a, b, r, mat=DARKER, rod_mat=STEEL, m=None):
    """A hydraulic ram from a to b: a cylinder for the first 60 %, a shiny rod for the rest, eyes at both ends."""
    a, b = Vector(a), Vector(b)
    mid = a.lerp(b, 0.6)
    return join([rod(coll, name, a, mid, r, mat, segs=12, m=m),
                 rod(coll, name + "Rod", mid, b, r * 0.5, rod_mat, segs=10, m=m),
                 cyl(coll, name + "EyeA", r * 0.9, r * 1.2, a, mat=mat, segs=12, m=m),
                 cyl(coll, name + "EyeB", r * 0.7, r * 1.0, b, mat=mat, segs=12, m=m)])
