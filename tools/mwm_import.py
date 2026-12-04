#!/usr/bin/env python3
"""Import Space Engineers .mwm models into a .blend laid out the way tools/mwm_build.py builds it, to base a new
model on a vanilla one (or to look at one).

Writes files: the .blend given with --out (never overwritten). Needs native Blender.

What it reads (tools/mwm_info.py, after the game's reader): positions, normals, texture coordinates, mesh parts
with their materials, sections, dummies and LOD references; a vanilla model's geometry is followed into its
GeometryDataAsset file (<Name>_LOD0.mwm).

What the .blend gets:
  - One top-level collection per model, named as mwm_build.py reads them: Main, LOD1, LOD2, …, and with --block
    also BS1, BS2, … (the definition's BuildProgressModels) and "BS1 LOD1", …; each LOD collection carries the
    model's lod_distance. Without --lods only Main (and the BS collections).
  - Per model one mesh object (vertices with the same position merged, so it can be edited; UVs and the stored
    normals kept per face corner as custom normals), one material slot per mesh part, each Blender material named
    after the vanilla material, as mwm_build.py expects.
  - Sections (what a dummy's highlight names) as separate mesh objects with the section's name, children of the
    model's mesh, as mwm_build.py needs them (only in Main: in other models they stay part of the mesh).
  - Dummies as empties (scale = box size, display size 0.5) with their custom data as custom properties, children
    of the model's mesh.
  - Axes as mwm_build.py exports them: model -X/+Y/-Z (the block's Left/Up/Front) are Blender +X/+Z/-Y.

What it cannot bring over:
  - Collision: the .mwm holds it as compiled Havok data. Add rigid-body meshes to Main yourself
    (kb/model-pipeline/collision.md).
  - Bones, skinning and animations (used by a few vanilla blocks for deformation): dropped.
  - Material techniques and textures stay the vanilla material's; a mesh part whose material is not in the Mod
    SDK's library (no textures, e.g. "SE_Blocks_PBR Slot #3") is reported: mwm_build.py refuses it until it is
    renamed to a library material or its faces are deleted.

Content derived from DLC models must carry the DLC flag (kb/publishing.md#dlc-content); the tool prints the
block's <DLC> with --block.

Usage:
    python3 tools/mwm_import.py <file.mwm> --out art/X.blend              # one model
    python3 tools/mwm_import.py <file.mwm> --lods --out art/X.blend       # with its LODs
    python3 tools/mwm_import.py --block LargeRefineryIndustrial --lods --out art/X.blend   # model, LODs, stages

Standard library only (the Blender side uses Blender's own numpy).
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mwm_build  # noqa: E402 (find_vanilla_block, the Mod SDK material library)
import mwm_info  # noqa: E402
import se_paths  # noqa: E402


class Fail(Exception):
    pass


def model_file(ref: str) -> Path:
    """A model path as a definition gives it (Models\\…\\X.mwm) to the file in the game's Content folder."""
    content = se_paths.find().get("content")
    if content is None:
        raise Fail("game Content folder not found (python3 tools/se_paths.py)")
    found = mwm_info.find_ci(content, ref if ref.lower().endswith(".mwm") else ref + ".mwm")
    if found is None:
        raise Fail(f"model {ref} not found under {content}")
    return found


def load(path: Path) -> dict:
    """The model's own tags (dummies, sections, LODs) and the geometry from its GeometryDataAsset file."""
    info = mwm_info.parse(path.read_bytes())
    geo = info
    if info.get("geometry_asset"):
        found = mwm_info.resolve(path, info["geometry_asset"])
        if found is None:
            raise Fail(f"{path.name}: geometry file {info['geometry_asset']} not found")
        geo = mwm_info.parse(found.read_bytes(), geometry=True)
    else:
        geo = mwm_info.parse(path.read_bytes(), geometry=True)
    if not geo.get("parts") or not geo.get("vertices"):
        raise Fail(f"{path.name}: no geometry")
    info["geometry"] = geo
    return info


def lod_files(path: Path, info: dict) -> list[tuple[float, Path]]:
    out = []
    for lod in info.get("lods", []):
        if lod["model"]:
            found = mwm_info.resolve(path, lod["model"])
            if found is None:
                raise Fail(f"{path.name}: LOD {lod['model']} not found")
            out.append((lod["distance"], found))
    return out


def write_model(work: Path, key: str, path: Path, info: dict, keep_sections: bool) -> dict:
    """Binary arrays for the Blender side; the manifest entry."""
    geo = info["geometry"]
    verts, normals, uvs = geo["vertices"], geo.get("normals") or [], geo.get("uvs") or []
    n = len(verts)
    if len(normals) != n:
        normals = []
    if len(uvs) != n:
        uvs = []
    (work / f"{key}.pos").write_bytes(struct.pack(f"<{3 * n}f", *[c for v in verts for c in v]))
    if normals:
        (work / f"{key}.nrm").write_bytes(struct.pack(f"<{3 * n}f", *[c for v in normals for c in v]))
    if uvs:
        (work / f"{key}.uv").write_bytes(struct.pack(f"<{2 * n}f", *[c for v in uvs for c in v]))
    parts, all_idx = [], []
    for p in geo["parts"]:
        mat = p["material"]["name"] if p["material"] else "None"
        parts.append({"material": mat, "start": len(all_idx), "count": len(p["indices"]),
                      "technique": p["material"]["technique"] if p["material"] else None})
        all_idx += p["indices"]
    (work / f"{key}.idx").write_bytes(struct.pack(f"<{len(all_idx)}i", *all_idx))
    sections = []
    if keep_sections:
        for s in info.get("sections", []):
            ranges = []
            for m in s["meshes"]:
                part = next((p for p in parts if p["material"] == m["material"]), None)
                if part is not None and m["count"]:
                    ranges.append([part["start"] + m["start"], m["count"]])
            if ranges:
                sections.append({"name": s["name"], "ranges": ranges})
    dummies = [{"name": d["name"], "matrix": d["matrix"],
                "props": {k: v for k, v in d["custom_data"].items() if k not in mwm_info.EXPORTER_KEYS}}
               for d in info.get("dummies", [])]
    return {"key": key, "file": str(path), "vertices": n, "normals": bool(normals), "uvs": bool(uvs),
            "parts": parts, "sections": sections, "dummies": dummies}


BLENDER_SCRIPT = r'''
import bpy, json, sys
import numpy as np
from mathutils import Matrix
a = json.loads(open(sys.argv[sys.argv.index("--") + 1]).read())
work = a["work"]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
scene = bpy.context.scene

# model (x, y, z) -> Blender (-x, z, y): the inverse of mwm_build.blender_to_model
M = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], dtype=np.float64)
AX = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

materials = {}
def material(name):
    if name not in materials:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        h = abs(hash(name))
        m.diffuse_color = (0.3 + (h % 7) / 12, 0.3 + (h // 7 % 7) / 12, 0.3 + (h // 49 % 7) / 12, 1)
        materials[name] = m
    return materials[name]

def build_mesh(name, pos, nrm, uv, tris, mat_of_tri, mats):
    # merge corners that share a position, so the mesh is connected where the model is
    q = np.round(pos[tris.reshape(-1)] / 1e-5).astype(np.int64)
    uniq, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    first = np.zeros(len(uniq), dtype=np.int64)
    first[inv[::-1]] = tris.reshape(-1)[::-1]
    co = pos[first]
    loops = inv.reshape(-1, 3)
    keep = (loops[:, 0] != loops[:, 1]) & (loops[:, 1] != loops[:, 2]) & (loops[:, 0] != loops[:, 2])
    loops, src = loops[keep], tris[keep]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    nt = len(loops)
    me.loops.add(3 * nt)
    me.loops.foreach_set("vertex_index", loops.ravel().astype(np.int32))
    me.polygons.add(nt)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * nt, 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", mat_of_tri[keep].astype(np.int32))
    for m in mats:
        me.materials.append(material(m))
    if uv is not None:
        layer = me.uv_layers.new(name="UVMap")
        t = uv[src.reshape(-1)].copy()
        t[:, 1] = 1.0 - t[:, 1]  # DirectX v (down) -> Blender v (up)
        layer.data.foreach_set("uv", t.astype(np.float32).ravel())
    # validate() may drop faces (duplicates); each corner carries its source vertex through it
    tag = me.attributes.new("mwm_src", "INT", "CORNER")
    tag.data.foreach_set("value", src.reshape(-1).astype(np.int32))
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    nl = len(me.loops)
    corner_src = np.zeros(nl, dtype=np.int32)
    me.attributes["mwm_src"].data.foreach_get("value", corner_src)
    me.attributes.remove(me.attributes["mwm_src"])
    nt = nl // 3
    if nrm is not None:
        n = nrm[corner_src]
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        # Blender averages custom normals over the faces around a vertex unless the edges between them are sharp:
        # an edge is sharp where the two faces' normals at either of its ends differ
        lv = np.zeros(3 * nt, dtype=np.int32)
        le = np.zeros(3 * nt, dtype=np.int32)
        me.loops.foreach_get("vertex_index", lv)
        me.loops.foreach_get("edge_index", le)
        nxt = np.arange(3 * nt).reshape(-1, 3)[:, [1, 2, 0]].reshape(-1)
        key = np.concatenate([le.astype(np.int64) * len(co) + lv, le.astype(np.int64) * len(co) + lv[nxt]])
        nn = np.concatenate([n, n[nxt]])
        order = np.argsort(key, kind="stable")
        k, v = key[order], nn[order]
        same = k[1:] == k[:-1]
        differ = same & (np.einsum("ij,ij->i", v[1:], v[:-1]) < 0.999)
        sharp = np.zeros(len(me.edges), dtype=bool)
        sharp[(k[1:][differ] // len(co)).astype(np.int64)] = True
        attr = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
        attr.data.foreach_set("value", sharp)
        me.normals_split_custom_set([tuple(x) for x in n])
    return me

report = {"objects": 0, "faces": 0}
for model in a["models"]:
    col = bpy.data.collections.new(model["collection"])
    scene.collection.children.link(col)
    if model.get("lod_distance") is not None:
        col["lod_distance"] = model["lod_distance"]
    k = model["key"]
    n = model["vertices"]
    pos = np.fromfile(f"{work}/{k}.pos", dtype=np.float32).reshape(n, 3).astype(np.float64) @ M.T
    nrm = np.fromfile(f"{work}/{k}.nrm", dtype=np.float32).reshape(n, 3).astype(np.float64) @ M.T if model["normals"] else None
    uv = np.fromfile(f"{work}/{k}.uv", dtype=np.float32).reshape(n, 2) if model["uvs"] else None
    idx = np.fromfile(f"{work}/{k}.idx", dtype=np.int32)
    mats = [p["material"] for p in model["parts"]]
    mat_of_idx = np.zeros(len(idx), dtype=np.int32)
    for i, p in enumerate(model["parts"]):
        mat_of_idx[p["start"]:p["start"] + p["count"]] = i
    in_section = np.zeros(len(idx), dtype=bool)
    section_tris = []
    for s in model["sections"]:
        sel = np.zeros(len(idx), dtype=bool)
        for start, count in s["ranges"]:
            sel[start:start + count] = True
        sel &= ~in_section
        in_section |= sel
        section_tris.append((s["name"], sel))
    def tris_of(sel):
        # the game's front faces are wound the other way round from Blender's: reversed here, so that Blender's
        # face normals point outwards (mwm_build.py's export turns them back; verified by building and comparing)
        t = idx[sel].reshape(-1, 3)[:, ::-1]
        m = mat_of_idx[sel].reshape(-1, 3)[:, 0]
        return t, m
    t, m = tris_of(~in_section)
    root = bpy.data.objects.new(model["object"], build_mesh(model["object"], pos, nrm, uv, t, m, mats))
    col.objects.link(root)
    report["objects"] += 1
    report["faces"] += len(root.data.polygons)
    for name, sel in section_tris:
        t, m = tris_of(sel)
        o = bpy.data.objects.new(name, build_mesh(name, pos, nrm, uv, t, m, mats))
        col.objects.link(o)
        o.parent = root
        report["objects"] += 1
        report["faces"] += len(o.data.polygons)
    for d in model["dummies"]:
        e = bpy.data.objects.new(d["name"], None)
        e.empty_display_type = "CUBE"
        e.empty_display_size = 0.5
        col.objects.link(e)
        r = d["matrix"]
        mm = Matrix(((r[0][0], r[1][0], r[2][0], r[3][0]), (r[0][1], r[1][1], r[2][1], r[3][1]),
                     (r[0][2], r[1][2], r[2][2], r[3][2]), (0, 0, 0, 1)))  # rows are axes: transpose
        e.parent = root
        e.matrix_world = AX @ mm @ AX.inverted()
        for key, val in d["props"].items():
            e[key] = val
    if model.get("hidden"):
        vl = bpy.context.view_layer.layer_collection.children[col.name]
        vl.hide_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=a["out"], compress=True)
print("MWM_IMPORT " + json.dumps(report))
'''


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("model", nargs="?", help="a .mwm file")
    ap.add_argument("--block", help="a vanilla block SubtypeId: its Model and BuildProgressModels")
    ap.add_argument("--lods", action="store_true", help="also import each model's LODs")
    ap.add_argument("--out", required=True, help="the .blend to write (must not exist)")
    ap.add_argument("--keep", action="store_true", help="keep the work folder")
    args = ap.parse_args()
    try:
        if bool(args.model) == bool(args.block):
            raise Fail("give a .mwm file or --block, not both")
        out = Path(args.out).resolve()
        if out.exists():
            raise Fail(f"{out} exists; the tool never overwrites")
        blender = shutil.which("blender")
        if blender is None:
            raise Fail("blender not found on PATH (native Blender, kb/model-pipeline.md)")
        stages: list[tuple[int, Path]] = []
        dlc = []
        if args.block:
            try:
                defn = mwm_build.find_vanilla_block(args.block)["block"]
            except mwm_build.Fail as e:
                raise Fail(str(e).replace("--like ", "--block ")) from e
            main_path = model_file(defn.findtext("Model") or "")
            for i, m in enumerate(defn.findall("BuildProgressModels/Model"), 1):
                stages.append((i, model_file(m.get("File", ""))))
            dlc = [d.text for d in defn.findall("DLC") if d.text]
        else:
            main_path = Path(args.model).resolve()
            if not main_path.is_file():
                raise Fail(f"{main_path} not found")
        work = Path(tempfile.mkdtemp(prefix="mwm_import_"))
        models, unknown = [], set()
        mats_dir = mwm_build.materials_dir()
        library = mwm_build.known_materials(mats_dir) if mats_dir and mats_dir.is_dir() else set()

        def add(collection: str, path: Path, distance: float | None, sections: bool, hidden: bool) -> dict:
            info = load(path)
            key = f"m{len(models)}"
            entry = write_model(work, key, path, info, sections)
            entry.update(collection=collection, object=f"{collection} {path.stem}", lod_distance=distance,
                         hidden=hidden)
            models.append(entry)
            for p in entry["parts"]:
                if library and p["material"] not in library:
                    unknown.add(p["material"])
            print(f"  {collection:<10} {path.name}: {info['geometry'].get('triangles', '?')} triangles, "
                  f"{len(entry['parts'])} parts, {len(entry['sections'])} sections, {len(entry['dummies'])} dummies")
            return info

        info = add("Main", main_path, None, True, False)
        if args.lods:
            for i, (dist, f) in enumerate(lod_files(main_path, info), 1):
                add(f"LOD{i}", f, dist, False, True)
        for bs, f in stages:
            binfo = add(f"BS{bs}", f, None, False, True)
            if args.lods:
                for i, (dist, lf) in enumerate(lod_files(f, binfo), 1):
                    add(f"BS{bs} LOD{i}", lf, dist, False, True)
        manifest = work / "manifest.json"
        manifest.write_text(json.dumps({"work": str(work), "out": str(out), "models": models}))
        script = work / "import.py"
        script.write_text(BLENDER_SCRIPT)
        out.parent.mkdir(parents=True, exist_ok=True)
        p = subprocess.run([blender, "--background", "--factory-startup", "--python", str(script), "--",
                            str(manifest)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           errors="replace")
        (work / "blender.log").write_text(p.stdout)
        line = next((x for x in p.stdout.splitlines() if x.startswith("MWM_IMPORT ")), None)
        if p.returncode != 0 or line is None or not out.is_file():
            raise Fail(f"Blender failed; output in {work / 'blender.log'}")
        rep = json.loads(line[len("MWM_IMPORT "):])
        print(f"mwm_import: wrote {out} ({len(models)} models, {rep['objects']} mesh objects, {rep['faces']} faces)")
        if unknown:
            print("  materials not in the Mod SDK library (mwm_build.py refuses them; rename to a library material "
                  "or delete their faces): " + ", ".join(sorted(unknown)))
        print("  no collision imported: add rigid-body meshes to Main (kb/model-pipeline/collision.md)")
        if dlc:
            print(f"  derived from DLC content: the block definition needs " +
                  "".join(f"<DLC>{d}</DLC>" for d in dlc) + " (kb/publishing.md#dlc-content)")
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
        return 0
    except Fail as e:
        print(f"mwm_import: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
