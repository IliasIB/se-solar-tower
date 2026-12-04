#!/usr/bin/env python3
"""Check a block model's .blend for problems that show only in game or in MwmBuilder's log.

Runs Blender headless on the file (BLENDER or blender on PATH) and checks every visible mesh of the given collections
(default: Main, LOD*, BS*; rigid-body collision meshes are skipped):

  flicker   faces that face the same way, lie closer than --gap (default 3 mm) or one and a half stored-position
            steps where those are coarser (4.4 mm at 3-4 m from the centre), and overlap, unless a face
            facing the other way lies over both, or (with --cells) they lie on a side of the block facing out; such
            pairs are pressed against a surface or a neighbouring block, so hidden, and only counted. In game they
            z-fight: the game stores vertex positions as scaled half floats, up to about 3 mm apart near 3.75 m from the block's
            centre, coarser further out (kb/model-pipeline/mwmbuilder.md), so surfaces that close can land on the same depth.
  sliver    triangles with two corners on one point once their positions are packed as the game stores them
            (PositionPacker: x/w, y/w, z/w as half floats, w = floor of the largest coordinate; steps of about 3 mm at
            3.7 m from the centre): exactly what MwmBuilder reports as degenerate (decompiled MwmBuilder 0.3.3).
  uv        triangles whose three UVs coincide or lie on a line once stored as half floats (as the .mwm stores them):
            MwmBuilder warns that such a face can make the whole model shaderless.
  bounds    with --cells X Y Z (Blender axes, large grid 2.5 m or --grid small 0.5 m): mesh parts outside the block,
            which is centred on the origin.

Usage:
    python3 tools/model_check.py art/models/X.blend [--cells 3 3 2] [--collections Main BS1] [--gap 0.003]

Exit code 0 = nothing found, 1 = problems listed, 2 = could not run. Read-only. Standard library only.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

SCRIPT = r'''
import bpy, bmesh, json, math, struct, sys
from collections import Counter, defaultdict
from mathutils import Vector
def half(x):
    return struct.unpack("<e", struct.pack("<e", x))[0]
def packed(v):
    """A position as the game stores it (PositionPacker in VRage.dll): w = floor(largest |coordinate|), at least 1
    and at most 2048, and x/w, y/w, z/w as half floats."""
    w = min(math.floor(max(abs(v.x), abs(v.y), abs(v.z))), 2048) or 1
    return Vector(half(c / w) * w for c in v)
a = json.loads(sys.argv[sys.argv.index("--") + 1])
want = a["collections"]
def picked(c):
    return any(c.name == w or (w.endswith("*") and c.name.startswith(w[:-1])) for w in want)
colls = [c for c in bpy.data.collections if picked(c)]
res = {"flicker": [], "sliver": Counter(), "uv": Counter(), "bounds": [], "collections": [c.name for c in colls]}
for coll in colls:
    faces = []
    for o in coll.all_objects:
        if o.type != "MESH" or o.rigid_body:
            continue
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.normal_update()
        uv = bm.loops.layers.uv.active
        for f in bm.faces:
            vs = [v.co.copy() for v in f.verts]
            # Degenerate as MwmBuilder sees it (ReportDegeneratedTriangles, MyUtils.IsWrongTriangle): two corners
            # within 0.01 mm of each other once the positions are packed
            q = [packed(v) for v in vs]
            if min((q[1] - q[0]).length_squared, (q[2] - q[1]).length_squared, (q[0] - q[2]).length_squared) <= 1e-10:
                res["sliver"][f"{coll.name}/{o.name}"] += 1
                continue
            if uv:
                # As stored: half floats, v pointing down (kb/assets.md, models)
                p, q, r = [Vector((half(l[uv].uv.x), half(1.0 - l[uv].uv.y))) for l in f.loops]
                if abs((q - p).cross(r - p)) < 1e-12:
                    res["uv"][f"{coll.name}/{o.name}"] += 1
            if f.calc_area() < 1e-6:
                continue
            n = f.normal.copy()
            faces.append((o.name, n, n.dot(vs[0]), vs, f.calc_center_median()))
        if a["half"]:
            lim = a["half"]
            for i in range(3):
                lo = min(v.co[i] for v in bm.verts) if bm.verts else 0
                hi = max(v.co[i] for v in bm.verts) if bm.verts else 0
                if lo < -lim[i] - 1e-3 or hi > lim[i] + 1e-3:
                    res["bounds"].append([coll.name, o.name, "XYZ"[i], round(lo, 3), round(hi, 3), lim[i]])
        bm.free()
    gap = a["gap"]
    def tol(F):
        """Flicker distance at a face: --gap, or one and a half stored-position steps where those are coarser."""
        c = F[4]
        w = min(math.floor(max(abs(c.x), abs(c.y), abs(c.z))), 2048) or 1
        return max(gap, 1.5 * w * 2.0 ** -10)
    cellsize = max(gap, 0.01)
    def overlap(A, B, eps=1e-3):
        n = A[1]; u = n.orthogonal().normalized(); v = n.cross(u)
        P = [(p.dot(u), p.dot(v)) for p in A[3]]; Q = [(p.dot(u), p.dot(v)) for p in B[3]]
        for poly in (P, Q):
            for i in range(len(poly)):
                (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
                ax, ay = y2 - y1, x1 - x2
                L = math.hypot(ax, ay)
                if L < 1e-9:
                    continue
                pa = [(x * ax + y * ay) / L for x, y in P]; pb = [(x * ax + y * ay) / L for x, y in Q]
                if min(max(pa), max(pb)) - max(min(pa), min(pb)) < eps:
                    return False
        return True
    buckets = defaultdict(list)
    for i, F in enumerate(faces):
        n = F[1]
        buckets[(round(n.x, 2), round(n.y, 2), round(n.z, 2), math.floor(F[2] / cellsize))].append(i)
    def covered(A, B):
        """True if a face facing the other way lies in the same plane over both: the pair is pressed against a
        surface (a foot on a floor, a plate on a wall) and cannot be seen."""
        n = A[1]
        key = (round(-n.x, 2), round(-n.y, 2), round(-n.z, 2))
        d = math.floor(-A[2] / cellsize)
        for dk in (-1, 0, 1):
            for j in buckets.get(key + (d + dk,), []):
                C = faces[j]
                if C[1].dot(n) < -0.999 and abs(C[2] + A[2]) <= tol(A) and overlap(C, A) and overlap(C, B):
                    return True
        return False
    def on_side(A):
        """True if the face lies on one of the block's sides facing out: a neighbouring block covers it."""
        if not a["half"]:
            return False
        n = A[1]
        for i in range(3):
            if abs(abs(n[i]) - 1) < 1e-3 and abs(A[2] - a["half"][i]) <= tol(A):
                return True
        return False
    hits = {}
    hidden = 0
    for key, idx in buckets.items():
        cand = idx + buckets.get(key[:3] + (key[3] - 1,), []) + buckets.get(key[:3] + (key[3] + 1,), [])
        for i in idx:
            A = faces[i]
            for j in cand:
                if j <= i:
                    continue
                B = faces[j]
                if A[1].dot(B[1]) < 0.999 or abs(A[2] - B[2]) > min(tol(A), tol(B)) or not overlap(A, B):
                    continue
                if covered(A, B) or on_side(A):
                    hidden += 1
                    continue
                k = (coll.name,) + tuple(sorted((A[0], B[0])))
                if k not in hits:
                    hits[k] = [0, [round(x, 3) for x in A[4]], round(abs(A[2] - B[2]) * 1000, 2)]
                hits[k][0] += 1
    res["flicker"] += [[k[0], k[1], k[2]] + v for k, v in sorted(hits.items(), key=lambda kv: -kv[1][0])]
    res["hidden"] = res.get("hidden", 0) + hidden
res["sliver"] = dict(res["sliver"]); res["uv"] = dict(res["uv"])
print("MODELCHECK" + json.dumps(res))
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("blend")
    ap.add_argument("--collections", nargs="+", default=["Main", "LOD*", "BS*"],
                    help="collections to check; a trailing * matches a prefix (default: Main LOD* BS*)")
    ap.add_argument("--cells", nargs=3, type=float, metavar=("X", "Y", "Z"),
                    help="block size in cells along Blender X, Y, Z, to check the bounds")
    ap.add_argument("--grid", choices=("large", "small"), default="large")
    ap.add_argument("--gap", type=float, default=0.003, help="flicker distance in metres (default 0.003)")
    args = ap.parse_args()
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if not blender or not os.path.isfile(args.blend):
        print("model_check: needs Blender (BLENDER or on PATH) and an existing .blend", file=sys.stderr)
        return 2
    cell = 2.5 if args.grid == "large" else 0.5
    half = [c * cell / 2 for c in args.cells] if args.cells else None
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(tmp, "check.py")
        with open(script, "w") as f:
            f.write(SCRIPT)
        cfg = json.dumps({"collections": args.collections, "half": half, "gap": args.gap})
        p = subprocess.run([blender, "-b", args.blend, "--python", script, "--", cfg], capture_output=True, text=True)
    line = next((l for l in p.stdout.splitlines() if l.startswith("MODELCHECK")), None)
    if line is None:
        print("model_check: Blender gave no result:\n" + (p.stdout + p.stderr)[-2000:], file=sys.stderr)
        return 2
    r = json.loads(line[len("MODELCHECK"):])
    print(f"model_check: {args.blend}: collections {', '.join(r['collections']) or '(none matched)'}")
    found = 0
    for coll, a, b, n, at, gap_mm in r["flicker"]:
        print(f"  flicker  {coll}: {a} / {b}: {n} face pair(s) {gap_mm} mm apart, e.g. at {tuple(at)}")
        found += 1
    for name, n in r["sliver"].items():
        print(f"  sliver   {name}: {n} triangle(s) that collapse in half-float positions")
        found += 1
    for name, n in r["uv"].items():
        print(f"  uv       {name}: {n} triangle(s) with zero-area UVs")
        found += 1
    for coll, o, axis, lo, hi, lim in r["bounds"]:
        print(f"  bounds   {coll}/{o}: {axis} {lo} .. {hi}, the block ends at ±{lim}")
        found += 1
    if r.get("hidden"):
        print(f"  ({r['hidden']} close face pair(s) pressed against an opposite surface, so hidden: not counted)")
    print("  nothing found" if not found else f"  {found} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
