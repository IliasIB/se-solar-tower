"""Pipe work: runs with smooth bends, flanges with bolts, bands, clamps, T-joint collars, valves, flexible hoses.

All points are in the caller's axes (apply `m` for a whole group). Radii in metres; vanilla's thick pipes are about
0.15-0.2 m, thin service lines 0.03-0.06 m.
"""
import math

from mathutils import Vector

from .core import DARK, DARKER, STEEL, YELLOW, R, T, box, cyl, frame, join, ring, rod, sweep


def centreline(points, bend_r, steps=8):
    """A polyline through `points` whose corners are replaced by circular arcs of radius bend_r (clamped so
    neighbouring arcs do not overlap)."""
    pts = [Vector(p) for p in points]
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        d1, d2 = (b - a), (c - b)
        l1, l2 = d1.length, d2.length
        d1.normalize()
        d2.normalize()
        turn = d1.angle(d2) if d1.dot(d2) < 0.99999 else 0.0
        if turn < 1e-3:
            out.append(b)
            continue
        cut = min(bend_r * math.tan(turn / 2), l1 / 2, l2 / 2)
        r = cut / math.tan(turn / 2)
        p0, p1 = b - d1 * cut, b + d2 * cut
        # Arc centre: from p0 towards the inside of the turn
        inward = (d2 - d1 * d1.dot(d2)).normalized()
        ctr = p0 + inward * r
        n = max(2, int(steps * turn / (math.pi / 2)))
        v0, v1 = p0 - ctr, p1 - ctr
        for k in range(n + 1):
            t = k / n
            # slerp between v0 and v1
            ang = v0.angle(v1)
            s = math.sin(ang)
            v = (math.sin((1 - t) * ang) / s) * v0 + (math.sin(t * ang) / s) * v1 if s > 1e-6 else v0
            out.append(ctr + v)
    out.append(pts[-1])
    # Two bends that use up a whole segment between them meet in one point: keep it once (a zero-length step
    # gives zero-area faces)
    return [p for i, p in enumerate(out) if i == 0 or (p - out[i - 1]).length > 1e-5]


def pipe(coll, name, points, r, mat, bend_r=None, segs=12, steps=8, flanges=False, m=None):
    """A pipe through points with bends of radius bend_r (default 2 r). flanges=True puts a flange at both ends."""
    path = centreline(points, bend_r if bend_r is not None else 2.0 * r, steps)
    parts = [sweep(coll, name, path, r, mat, segs=segs, m=m)]
    if flanges:
        for k, (p, q) in enumerate(((path[0], path[1]), (path[-1], path[-2]))):
            d = (Vector(q) - Vector(p)).normalized()
            parts.append(flange(coll, f"{name}Flange{k}", Vector(p) + d * 0.03, d, r, m=m))
    return parts[0] if len(parts) == 1 else join(parts)


def hose(coll, name, points, r, mat=DARK, segs=8, per_span=6, m=None):
    """A flexible hose: a smooth Catmull-Rom curve through points."""
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    path = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(per_span):
            t = k / per_span
            path.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                               + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    path.append(pts[-1])
    return sweep(coll, name, path, r, mat, segs=segs, m=m)


def flange(coll, name, at, axis, r, bolts=8, mat=DARKER, bolt_mat=STEEL, gasket=YELLOW, m=None):
    """A bolted flange pair round a pipe of radius r at point `at`, facing along axis: two rings, a coloured
    gasket between them, a ring of bolt heads on each face."""
    f = frame(at, axis)
    if m is not None:
        f = m @ f
    ro, t = r * 1.55, max(0.02, r * 0.28)
    parts = [cyl(coll, name, ro, t, (0, 0, -t / 2 - 0.004), mat=mat, segs=24, bevel=t * 0.2, m=f),
             cyl(coll, name + "B", ro, t, (0, 0, t / 2 + 0.004), mat=mat, segs=24, bevel=t * 0.2, m=f),
             cyl(coll, name + "Gasket", ro * 0.97, 0.008, (0, 0, 0), mat=gasket, segs=24, m=f)]
    br = max(0.008, r * 0.12)
    for k in range(bolts):
        a = 2 * math.pi * (k + 0.5) / bolts
        x, y = (ro - br * 1.8) * math.cos(a), (ro - br * 1.8) * math.sin(a)
        for s in (-1, 1):
            parts.append(cyl(coll, f"{name}Bolt{k}{s}", br, br * 1.2, (x, y, s * (t + 0.004 + br * 0.6)),
                             mat=bolt_mat, segs=6, m=f))
    return join(parts)


def band(coll, name, at, axis, r, width=0.05, mat=YELLOW, m=None):
    """A coloured marker band round a pipe (vanilla marks lines this way)."""
    f = frame(at, axis)
    return cyl(coll, name, r * 1.04, width, (0, 0, 0), mat=mat, segs=16, m=f if m is None else m @ f)


def collar(coll, name, at, axis, r, length=None, mat=DARKER, m=None):
    """A reinforcing collar (at a T-joint or where a pipe enters a wall)."""
    f = frame(at, axis)
    length = length or r * 1.6
    return cyl(coll, name, r * 1.25, length, (0, 0, 0), mat=mat, segs=16, bevel=r * 0.15,
               m=f if m is None else m @ f)


def clamp(coll, name, at, axis, r, wall, mat=DARKER, m=None):
    """A strap round the pipe at `at` (pipe along axis) on a bracket reaching back to the wall in direction `wall`
    (a vector from the pipe's centre to the wall surface)."""
    w = Vector(wall)
    f = frame(at, axis, y=w)       # local +Y towards the wall
    if m is not None:
        f = m @ f
    strap = ring(coll, name, r * 1.18, r * 1.02, max(0.04, r * 0.5), mat, segs=16, m=f)
    reach = w.length
    bracket = box(coll, name + "Bracket", (r * 0.8, max(reach - r - 0.015, 0.02), max(0.04, r * 0.5) * 0.6),
                  (0, (r + reach - 0.015) / 2, 0), mat, bevel=0.008, m=f)
    foot = box(coll, name + "Foot", (r * 1.8, 0.03, max(0.08, r * 0.9)), (0, reach - 0.015, 0), mat, bevel=0.006, m=f)
    return join([strap, bracket, foot])


def valve(coll, name, at, axis, r, up=(0, 0, 1), mat=DARKER, wheel=YELLOW, m=None):
    """A gate valve on a pipe running along axis: body, bonnet towards `up`, handwheel on top."""
    f = frame(at, axis, y=up)       # local +Y = up
    if m is not None:
        f = m @ f
    parts = [cyl(coll, name, r * 1.5, r * 2.6, (0, 0, 0), mat=mat, segs=16, bevel=r * 0.2, m=f)]
    stem = f @ R(-math.pi / 2, "X")   # local +Z of the stem = valve up
    parts.append(cyl(coll, name + "Bonnet", r * 0.8, r * 2.0, (0, 0, r * 2.0), mat=mat, segs=12, bevel=r * 0.1, m=stem))
    # Up to the hub's middle, so its end is not a few millimetres under the hub's face
    parts.append(cyl(coll, name + "Stem", r * 0.15, r * 1.3, (0, 0, r * 3.45), mat=STEEL, segs=8, m=stem))
    parts.append(ring(coll, name + "Wheel", r * 1.6, r * 1.35, r * 0.25, wheel, segs=20, m=stem @ T(0, 0, r * 4.1)))
    parts.append(cyl(coll, name + "Hub", r * 0.3, r * 0.3, (0, 0, r * 4.1), mat=wheel, segs=12, m=stem))
    for k in range(3):
        a = k * 2 * math.pi / 3
        c, s = math.cos(a), math.sin(a)
        # Between hub and rim, not into either: a spoke's facets would lie a few millimetres under their faces
        parts.append(rod(coll, f"{name}Spoke{k}", (r * 0.31 * c, r * 0.31 * s, r * 4.1), (r * 1.34 * c, r * 1.34 * s, r * 4.1),
                         r * 0.1, wheel, segs=6, m=stem))
    return join(parts)

