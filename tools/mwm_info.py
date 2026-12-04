#!/usr/bin/env python3
"""Print what a Space Engineers .mwm model contains: format version, size, mesh parts with their materials and
textures, sections, dummies (position, size, custom data), LOD references and whether collision is embedded.

Use it to check a model after building it (tools/mwm_build.py) or to see how a vanilla model is put together, e.g.
which dummies a vanilla block has and what custom data they carry.

Vanilla blocks keep their geometry in a second file: the .mwm itself holds dummies, sections, LODs and collision,
and a GeometryDataAsset tag names the file with the mesh parts (usually <Name>_LOD0). The parts are read from there.
Referenced models (that file and the LODs) are looked up the way the game does: under the folder above the first
"models" in the file's path, then in the game's Content folder (decompiled MyLODDescriptor.GetModelAbsoluteFilePath);
a reference found in neither is marked MISSING.

The layout follows the game's reader (decompiled VRage.Render.dll: MyModelImporter.LoadTagData, MyMeshPartInfo,
MyMaterialDescriptor, MyMeshSectionInfo, MyLODDescriptor; see kb/assets.md#models-mwm). Files in the old format
(version below 1066002, no tag index) are reported but not parsed.

Usage:
    python3 tools/mwm_info.py Content/Models/Cubes/Large/X.mwm      # summary
    python3 tools/mwm_info.py X.mwm --matrix                        # also each dummy's full matrix
    python3 tools/mwm_info.py X.mwm Y.mwm --json                    # machine-readable, one object per file
    python3 tools/mwm_info.py X.mwm --only dummies                  # one part: parts, sections, dummies, lods
    python3 tools/mwm_info.py X.mwm --all-data                      # also exporter noise in dummy custom data

Dummy positions and matrices are in model space, metres, as stored (rows of the matrix: the dummy's X, Y and Z axes,
then its position). "size" is the length of each axis, i.e. the box size for detector dummies, which are unit cubes
scaled by their matrix (kb/assets.md#dummies-the-game-reads). Custom data keys that 3ds Max/FBX exporters write on
every node (UserProperties, IsNull, InheritType, …) are hidden unless --all-data is given.

Read-only. Exit code 0 if every file parsed and every referenced model was found, 1 otherwise. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import se_paths  # noqa: E402

NEW_FORMAT = 1066002  # from this version on a tag index follows the header (MyModelImporter.LoadTagData)
# Keys exporters put on every FBX node; they mean nothing to the game. Hidden unless --all-data.
EXPORTER_KEYS = {"UserProperties", "IsNull", "InheritType", "DefaultAttributeIndex", "MaxHandle", "ScalingMax",
                 "LastPose", "fromFBX"}


class Reader:
    def __init__(self, data: bytes, pos: int = 0):
        self.d, self.p = data, pos

    def take(self, fmt: str):
        vals = struct.unpack_from("<" + fmt, self.d, self.p)
        self.p += struct.calcsize("<" + fmt)
        return vals if len(vals) > 1 else vals[0]

    def i32(self) -> int:
        return self.take("i")

    def f32(self) -> float:
        return self.take("f")

    def boolean(self) -> bool:
        return self.take("B") != 0

    def string(self) -> str:
        """.NET BinaryWriter string: 7-bit encoded length, then UTF-8 bytes."""
        n = shift = 0
        while True:
            b = self.d[self.p]
            self.p += 1
            n |= (b & 0x7F) << shift
            shift += 7
            if b < 0x80:
                break
        s = self.d[self.p:self.p + n]
        if len(s) != n:
            raise ValueError("string runs past the end of the file")
        self.p += n
        return s.decode("utf-8", "replace")

    def pairs(self) -> dict[str, str]:
        return {self.string(): self.string() for _ in range(self.i32())}


def read_material(r: Reader, version: int) -> dict:
    name = r.string() or None
    if version < 1052002:
        tex = {k: v for k, v in (("DiffuseTexture", r.string()), ("NormalTexture", r.string())) if v}
    else:
        tex = r.pairs()
    user = r.pairs() if version >= 1068001 else {}
    if version < 1157001:
        r.take("7f")
    technique = str(r.i32()) if version < 1052001 else r.string()
    mat = {"name": name, "technique": technique, "textures": tex}
    if user:
        mat["user_data"] = user
    if technique == "GLASS":
        if version >= 1043001:
            mat["glass_cw"], mat["glass_ccw"], mat["glass_smooth_normals"] = r.string(), r.string(), r.boolean()
        else:
            r.take("4f")
    return mat


def read_parts(r: Reader, version: int, geometry: bool = False) -> list[dict]:
    parts = []
    for _ in range(r.i32()):
        r.i32()  # material hash: not used by the game (kb/model-pipeline/mwmbuilder.md)
        if version < 1052001:
            r.i32()
        n = r.i32()
        indices = list(struct.unpack_from(f"<{n}i", r.d, r.p)) if geometry else None
        r.p += 4 * n
        part = {"triangles": n // 3, "material": read_material(r, version) if r.boolean() else None}
        if geometry:
            part["indices"] = indices
        parts.append(part)
    return parts


def read_sections(r: Reader) -> list[dict]:
    out = []
    for _ in range(r.i32()):
        name = r.string()
        meshes = [{"material": r.string(), "start": r.i32(), "count": r.i32()} for _ in range(r.i32())]
        out.append({"name": name, "meshes": meshes})
    return out


def read_dummies(r: Reader) -> list[dict]:
    out = []
    for _ in range(r.i32()):
        name = r.string()
        m = r.take("16f")
        rows = [list(m[i * 4:i * 4 + 4]) for i in range(4)]
        out.append({
            "name": name,
            "position": rows[3][:3],
            "size": [math.sqrt(sum(x * x for x in row[:3])) for row in rows[:3]],
            "matrix": rows,
            "custom_data": r.pairs(),
        })
    return out


def read_lods(r: Reader) -> list[dict]:
    out = []
    for _ in range(r.i32()):
        dist, model, quality = r.f32(), r.string(), r.string()
        out.append({"distance": dist, "model": model or None, "render_quality": quality or None})
    return out


def read_vertices(r: Reader) -> list[tuple[float, float, float]]:
    """Positions: HalfVector4 (x, y, z, scale), position = scale * (x, y, z) (decompiled VRage.dll,
    VRage.Import.PositionPacker.UnpackPosition)."""
    n = r.i32()
    raw = struct.unpack_from(f"<{4 * n}e", r.d, r.p)
    r.p += 8 * n
    return [(raw[i] * raw[i + 3], raw[i + 1] * raw[i + 3], raw[i + 2] * raw[i + 3]) for i in range(0, 4 * n, 4)]


def read_normals(r: Reader) -> list[tuple[float, float, float]]:
    """Normals: Byte4 holding two 15-bit values and the sign of z (decompiled VRage.dll,
    VRage.Import.VF_Packer.UnpackNormal)."""
    n = r.i32()
    raw = struct.unpack_from(f"<{4 * n}B", r.d, r.p)
    r.p += 4 * n
    out = []
    for i in range(0, 4 * n, 4):
        x, y, z, w = raw[i:i + 4]
        sign = 1.0 if y > 127.5 else -1.0
        if sign > 0:
            y -= 128
        a = 2.0 * (x + 256.0 * y) / 32767.0 - 1.0
        b = 2.0 * (z + 256.0 * w) / 32767.0 - 1.0
        out.append((a, b, sign * math.sqrt(max(0.0, 1.0 - a * a - b * b))))
    return out


def read_uvs(r: Reader) -> list[tuple[float, float]]:
    """Texture coordinates: HalfVector2 (MyModelImporter.ReadArrayOfHalfVector2), DirectX convention (v down)."""
    n = r.i32()
    raw = struct.unpack_from(f"<{2 * n}e", r.d, r.p)
    r.p += 4 * n
    return [(raw[i], raw[i + 1]) for i in range(0, 2 * n, 2)]


def parse(data: bytes, geometry: bool = False) -> dict:
    """The model's tags as a dict. With geometry, also "vertices", "normals", "uvs" and each part's "indices" (not
    followed into a GeometryDataAsset file; use load_geometry for that)."""
    r = Reader(data)
    info: dict = {"header": r.string()}
    if info["header"] != "Debug":  # every model starts with the "Debug" tag (MyImporterConstants.TAG_DEBUG)
        raise ValueError("not a .mwm (no Debug tag at the start)")
    meta = [r.string() for _ in range(r.i32())]
    info["meta"] = meta
    version = 0
    if meta and "Version:" in meta[0]:
        version = int(meta[0].replace("Version:", ""))
    info["version"] = version
    if version < NEW_FORMAT:
        info["old_format"] = True
        return info
    index = {r.string(): r.i32() for _ in range(r.i32())}
    info["tags"] = list(index)

    def at(tag: str) -> Reader | None:
        if tag not in index:
            return None
        t = Reader(data, index[tag])
        t.string()  # the tag name again
        return t

    if t := at("BoundingBox"):
        info["bounding_box"] = {"min": list(t.take("3f")), "max": list(t.take("3f"))}
    if t := at("BoundingSphere"):
        info["bounding_sphere"] = {"center": list(t.take("3f")), "radius": t.f32()}
    if t := at("ModelInfo"):
        info["triangles"], info["vertices"] = t.i32(), t.i32()
    for tag, key in (("RescaleFactor", "rescale_factor"), ("PatternScale", "pattern_scale")):
        if t := at(tag):
            info[key] = t.f32()
    if t := at("MeshParts"):
        info["parts"] = read_parts(t, version, geometry)
    if geometry and (t := at("Vertices")):
        info["vertices"] = read_vertices(t)
    if geometry and (t := at("Normals")):
        info["normals"] = read_normals(t)
    if geometry and (t := at("TexCoords0")):
        info["uvs"] = read_uvs(t)
    if t := at("Sections"):
        info["sections"] = read_sections(t)
    if t := at("Dummies"):
        info["dummies"] = read_dummies(t)
    if t := at("LODs"):
        info["lods"] = read_lods(t)
    for tag, key in (("HavokCollisionGeometry", "collision_bytes"), ("HavokDestructionGeometry", "destruction_bytes")):
        if t := at(tag):
            info[key] = t.i32()
    if t := at("Bones"):
        info["bones"] = t.i32()
    if t := at("GeometryDataAsset"):
        info["geometry_asset"] = t.string()
    return info


def find_ci(base: Path, rel: str) -> Path | None:
    """base/rel, matching each component case-insensitively (the game runs on a case-insensitive file system)."""
    cur = base
    for part in [x for x in rel.replace("\\", "/").split("/") if x]:
        nxt = cur / part
        if not nxt.exists():
            try:
                nxt = next((c for c in cur.iterdir() if c.name.lower() == part.lower()), None)
            except OSError:
                nxt = None
            if nxt is None:
                return None
        cur = nxt
    return cur if cur.is_file() else None


_content: list = []


def resolve(parent: Path, model: str) -> Path | None:
    """Where the game finds a referenced model (MyLODDescriptor.GetModelAbsoluteFilePath): the parent's absolute
    path up to the first "models" (case-insensitive, anywhere in the path), plus the reference; else Content/."""
    if ".mwm" not in model:  # case-sensitive, as in the game
        model += ".mwm"
    full = str(parent.resolve())
    i = full.lower().find("models")
    if i < 0:
        return None
    if hit := find_ci(Path(full[:i] or os.sep), model):
        return hit
    if not _content:
        _content.append(se_paths.find().get("content"))
    return find_ci(_content[0], model) if _content[0] else None


def add_references(path: Path, info: dict) -> bool:
    """Resolve the geometry file and the LODs; read the mesh parts from the geometry file. False if any is missing."""
    ok = True
    if geo := info.get("geometry_asset"):
        found = resolve(path, geo)
        info["geometry_file"] = str(found) if found else None
        if found is None:
            ok = False
        elif found.resolve() != path.resolve() and "parts" not in info:
            try:
                sub = parse(found.read_bytes())
                if "parts" in sub:
                    info["parts"] = sub["parts"]
            except (OSError, ValueError, IndexError, struct.error):
                info["geometry_file_unreadable"] = True
                ok = False
    for lod in info.get("lods", []):
        if lod["model"]:
            found = resolve(path, lod["model"])
            lod["file"] = str(found) if found else None
            ok &= found is not None
    return ok


def load_geometry(path: Path) -> list[tuple[str | None, tuple, tuple, tuple]]:
    """Triangles (material name, v0, v1, v2) of a model, in model space, metres; follows GeometryDataAsset."""
    info = parse(path.read_bytes(), geometry=True)
    if "parts" not in info and info.get("geometry_asset"):
        found = resolve(path, info["geometry_asset"])
        if found is None:
            raise ValueError(f"geometry file {info['geometry_asset']} not found")
        info = parse(found.read_bytes(), geometry=True)
    verts = info.get("vertices", [])
    tris = []
    for part in info.get("parts", []):
        mat = part["material"]["name"] if part["material"] else None
        idx = part["indices"]
        tris += [(mat, verts[idx[i]], verts[idx[i + 1]], verts[idx[i + 2]]) for i in range(0, len(idx) - 2, 3)]
    return tris


def show(value: str) -> str:
    return json.dumps(value, ensure_ascii=False) if any(c in value for c in " \n\t\"=") else value


def fmt_vec(v, nd: int = 3) -> str:
    return "(" + ", ".join(f"{x:.{nd}f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(x) >= 0.5 * 10 ** -nd
                           else "0" for x in v) + ")"


def print_info(path: Path, info: dict, only: str | None, matrix: bool, all_data: bool) -> None:
    print(f"== {path}")
    if info.get("old_format"):
        print(f"  old format (version {info['version']}), not parsed")
        return
    if only is None:
        print(f"  version {info['version']}  tags: {len(info['tags'])}")
        if "bounding_box" in info:
            bb = info["bounding_box"]
            size = [b - a for a, b in zip(bb["min"], bb["max"])]
            print(f"  bounds {fmt_vec(bb['min'])} .. {fmt_vec(bb['max'])}  size {fmt_vec(size)}")
        if "triangles" in info:
            print(f"  {info['triangles']} triangles, {info['vertices']} vertices")
        extra = []
        if info.get("rescale_factor", 1.0) != 1.0:
            extra.append(f"rescale {info['rescale_factor']:g}")
        if info.get("pattern_scale", 1.0) != 1.0:
            extra.append(f"pattern scale {info['pattern_scale']:g}")
        extra.append(f"collision {info['collision_bytes']} bytes" if info.get("collision_bytes") else "no collision")
        if info.get("destruction_bytes"):
            extra.append(f"destruction {info['destruction_bytes']} bytes")
        if info.get("bones"):
            extra.append(f"{info['bones']} bones")
        print("  " + ", ".join(extra))
        if "geometry_asset" in info:
            where = info["geometry_file"] or "MISSING"
            print(f"  geometry in {info['geometry_asset']} -> {where}")
    if only in (None, "parts"):
        parts = info.get("parts", [])
        src = " from the geometry file" if parts and "geometry_asset" in info else ""
        print(f"  parts ({len(parts)}){src}:")
        for p in parts:
            m = p["material"]
            if m is None:
                print(f"    (no material)  {p['triangles']} tris")
                continue
            print(f"    {m['name']}  [{m['technique']}]  {p['triangles']} tris")
            for k, v in m["textures"].items():
                print(f"      {k}: {v}")
            for k, v in m.get("user_data", {}).items():
                print(f"      user {k}: {v}")
            if "glass_cw" in m:
                print(f"      glass CW {m['glass_cw']}, CCW {m['glass_ccw']}, smooth normals {m['glass_smooth_normals']}")
    if only in (None, "sections"):
        secs = info.get("sections", [])
        print(f"  sections ({len(secs)}):")
        for s in secs:
            meshes = ", ".join(f"{m['material']} [{m['start']}+{m['count']}]" for m in s["meshes"])
            print(f"    {s['name']}: {meshes}")
    if only in (None, "dummies"):
        dums = info.get("dummies", [])
        print(f"  dummies ({len(dums)}):")
        for d in dums:
            data = {k: v for k, v in d["custom_data"].items() if all_data or k not in EXPORTER_KEYS}
            cd = "  " + " ".join(f"{k}={show(v)}" for k, v in data.items()) if data else ""
            print(f"    {d['name']}  at {fmt_vec(d['position'])}  size {fmt_vec(d['size'])}{cd}")
            if matrix:
                for row in d["matrix"]:
                    print(f"        {fmt_vec(row, 4)}")
    if only in (None, "lods"):
        lods = info.get("lods", [])
        print(f"  lods ({len(lods)}):")
        for lod in lods:
            q = f"  quality {lod['render_quality']}" if lod["render_quality"] else ""
            miss = "  MISSING" if lod["model"] and not lod.get("file") else ""
            print(f"    {lod['distance']:g} m: {lod['model']}{q}{miss}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path, help=".mwm files")
    ap.add_argument("--json", action="store_true", help="print JSON (a list, one object per file)")
    ap.add_argument("--only", choices=("parts", "sections", "dummies", "lods"), help="print only this part")
    ap.add_argument("--matrix", action="store_true", help="print each dummy's full matrix")
    ap.add_argument("--all-data", action="store_true", help="also show exporter keys in dummy custom data")
    args = ap.parse_args()

    ok = True
    results = []
    for path in args.files:
        try:
            info = parse(path.read_bytes())
        except (OSError, ValueError, IndexError, struct.error, UnicodeDecodeError) as e:
            print(f"{path}: cannot read: {e}", file=sys.stderr)
            ok = False
            continue
        ok &= add_references(path, info)
        if args.json:
            if not args.matrix:
                for d in info.get("dummies", []):
                    d.pop("matrix")
            results.append({"file": str(path), **info})
        else:
            print_info(path, info, args.only, args.matrix, args.all_data)
    if args.json:
        print(json.dumps(results, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
