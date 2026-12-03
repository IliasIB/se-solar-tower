#!/usr/bin/env python3
"""Build a Space Engineers .mwm from a .blend on Linux, without SEUT (the Wine route in kb/model-pipeline.md).

Four steps, the same ones SEUT runs on Windows:

  1. Blender (headless) exports the visible meshes to <Name>.fbx and the collision meshes to <Name>.hkt.fbx
  2. FBXImporter.exe (Wine) turns <Name>.hkt.fbx into a raw <Name>.hkt
  3. Havok's hctStandAloneFilterManager.exe (Wine) makes the final <Name>.hkt (rigid bodies)
  4. MwmBuilder.exe (Wine, on Wine Mono) builds <Name>.mwm from the FBX, an XML and the .hkt

What the .blend must look like:
  - Visual meshes: every mesh object in the scene that has no rigid body and is not hidden from render.
  - Collision: every mesh object with a Blender rigid body (Physics tab). Its shape (Box, Sphere, Capsule,
    Cylinder, Convex Hull, Mesh), mass, friction, restitution and margin are passed to Havok. At most 10, no
    Compound shape. None means the model has no collision.
  - Materials: each material is named after a vanilla SE material (e.g. PaintedMetal_Darker) and becomes a
    <MaterialRef>; names are checked against the Mod SDK's material library. Custom materials with their own
    textures are not supported yet. Materials without an Image Texture node on Base Color get a placeholder one in
    the export (MwmBuilder drops materials that have no diffuse texture); the .blend is never saved.
  - Size: 1 Blender unit = 1 m. A large-grid block is 2.5 m.
  LODs, build stages, subparts and dummies (empties) are not handled.

Needs: Blender (native, not flatpak), Wine, the framework's Wine prefix with Wine Mono and Havok Content Tools
2013 installed (setup: kb/model-pipeline.md#route-b-wine-on-linux-experimental and #collision-under-wine), and the
Space Engineers Mod SDK. MwmBuilder, FBXImporter.exe and SEUT's default.hko are downloaded once into tools/.cache/
(pinned versions, SHA-256 checked).

Usage:
    python3 tools/mwm_build.py --check                         # what is installed, what is missing
    python3 tools/mwm_build.py art/Box.blend --out MyMod/Content/Models/Cubes/Large
    python3 tools/mwm_build.py art/Box.blend --name ABC_LG_Box --out … --keep   # keep the work folder

Writes: the .mwm into --out (overwriting one of the same name), a work folder in the system temp dir (deleted
unless --keep or the build fails), and the downloads in tools/.cache/. Exit code 0 = .mwm written, 1 = a step
failed, 2 = bad usage or missing setup. Environment: SE_WINE_PREFIX (default ~/.local/share/se-modding/wine),
BLENDER (default: blender on PATH). Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import se_paths  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
CACHE = REPO / "tools/.cache"
DEFAULT_PREFIX = Path.home() / ".local/share/se-modding/wine"
HAVOK_FILTER = "drive_c/Program Files/Havok/HavokContentTools/hctStandAloneFilterManager.exe"
WINE_MONO = "drive_c/windows/mono"

SEUT_COMMIT = "f580b97832e8c20adca7d7e5d1765421c0c11b11"
SEUT_RAW = f"https://raw.githubusercontent.com/enenra/space-engineers-utilities/{SEUT_COMMIT}/space-engineers-utilities"
DOWNLOADS = {
    # cache file name: (url, sha256)
    "StollieMWMBuilder_0.3.3.zip": (
        "https://github.com/stolliemods/MWMBuilder/releases/download/v0.3.3/StollieMWMBuilder_0.3.3.zip",
        "25510386b1f0bf3a0e12d7f2eec111a283b5f66937adc568984d98e0cdfc26d0"),
    "FBXImporter.exe": (
        f"{SEUT_RAW}/tools/FBXImporter.exe",
        "8ee66a47d86b1fb5679d1833ce4b777f0343da0c0599a56d6c01d9a3146a4fa2"),
    "default.hko": (
        f"{SEUT_RAW}/export/havok/default.hko",
        "6132c0b600567df2e4beb35b7cc631aef98db11991460191341e36d73b12345d"),
}
MWMBUILDER_DIR = CACHE / "MwmBuilder-0.3.3"

# Runs inside Blender. Arguments come as one JSON string after "--".
BLENDER_SCRIPT = r'''
import bpy, json, sys
a = json.loads(sys.argv[sys.argv.index("--") + 1])
report = {"visual": [], "collision": [], "materials": [], "placeholders": [], "errors": [], "warnings": []}
SHAPES = {"CONVEX_HULL": "Hull", "BOX": "Box", "SPHERE": "Sphere", "CYLINDER": "Cylinder",
          "CAPSULE": "Capsule", "MESH": "Mesh", "CONE": "Hull"}  # SEUT: export/seut_custom_fbx_exporter.py

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
collision = [o for o in meshes if o.rigid_body is not None]
visual = [o for o in meshes if o.rigid_body is None and not o.hide_render]
report["visual"] = [o.name for o in visual]
report["collision"] = [o.name for o in collision]
if not visual:
    report["errors"].append("no visual mesh: every mesh has a rigid body or is hidden from render")

def has_diffuse_image(mat):
    for link in mat.node_tree.links:
        if link.from_node.type == "TEX_IMAGE" and link.to_socket.name == "Base Color":
            return True
    return False

seen = set()
for o in visual:
    if not o.material_slots or any(s.material is None for s in o.material_slots):
        report["errors"].append(f"{o.name}: a face without material (every slot needs a vanilla material)")
    for s in o.material_slots:
        m = s.material
        if m is None or m.name in seen:
            continue
        seen.add(m.name)
        report["materials"].append(m.name)
        if m.node_tree is None:
            m.use_nodes = True
        if not has_diffuse_image(m):
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if "Base Color" in n.inputs), None)
            if bsdf is None:
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            img = bpy.data.images.new(m.name + "_cm", 4, 4)
            img.source = "FILE"
            img.filepath = m.name + "_cm.dds"
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            report["placeholders"].append(m.name)

if len(collision) > 10:
    report["errors"].append(f"{len(collision)} collision objects; Havok takes at most 10 (join some)")
for o in collision:
    rb = o.rigid_body
    if rb.collision_shape == "COMPOUND":
        report["errors"].append(f"{o.name}: Compound collision shape is not supported")
    if rb.collision_shape == "CONE":
        report["warnings"].append(f"{o.name}: Cone is not a Havok shape; exported as Hull")
    if o.modifiers:
        report["warnings"].append(f"{o.name}: has modifiers; SEUT requires them applied (the export applies them)")
    o["hkTypeRigidBody"] = "hkRigidBody"
    o["mass"] = float(rb.mass)
    o["friction"] = float(rb.friction)
    o["restitution"] = float(rb.restitution)
    o["hkTypeShape"] = "hkShape"
    o["shapeType"] = SHAPES.get(rb.collision_shape, rb.collision_shape)
    if rb.use_margin:
        o["extraRadius"] = float(rb.collision_margin)

# Export settings from SEUT (export/seut_export_utils.py, export_to_fbxfile), except the scale: with the stock
# exporter 0.01 gives true size (kb/model-pipeline.md#mwmbuilder-without-seut).
common = dict(use_selection=True, object_types={"MESH"}, global_scale=0.01, apply_scale_options="FBX_SCALE_NONE",
              axis_forward="Z", axis_up="Y", mesh_smooth_type="OFF", use_subsurf=False, use_mesh_modifiers=True,
              use_mesh_edges=False, use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode="AUTO",
              embed_textures=False)

def export(objs, path, havok):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_custom_props=havok, bake_space_transform=havok, **common)

def bake_world_into_mesh(objs):
    # The game keeps only the shapes of a .hkt and drops each rigid body's transform (MyModel loads it with
    # HkShapeLoader.LoadShapesListFromBuffer), so every offset and rotation must be in the vertices
    # (kb/model-pipeline.md#collision-under-wine). Each object goes to the origin with its world transform baked
    # into a copy of its mesh; bake_space_transform then puts the vertices into SE axes.
    from mathutils import Matrix
    world = {o.name: o.matrix_world.copy() for o in objs}
    for o in objs:
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(world[o.name])
        o.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()

if not report["errors"]:
    export(visual, a["fbx"], False)
    if collision:
        bake_world_into_mesh(collision)
        export(collision, a["hkt_fbx"], True)
with open(a["report"], "w") as f:
    json.dump(report, f)
'''


class Fail(Exception):
    pass


def winpath(p: Path) -> str:
    return "Z:" + str(p.resolve()).replace("/", "\\")


def wine_prefix() -> Path:
    return Path(os.environ.get("SE_WINE_PREFIX", DEFAULT_PREFIX)).expanduser()


def blender_exe() -> str | None:
    return os.environ.get("BLENDER") or shutil.which("blender")


def materials_dir() -> Path | None:
    sdk = se_paths.find().get("mod_sdk")
    return sdk / "OriginalContent/Materials" if sdk else None


def check_setup() -> list[tuple[str, bool, str]]:
    """(what, ok, detail) for every prerequisite."""
    prefix = wine_prefix()
    mats = materials_dir()
    b = blender_exe()
    rows = [
        ("Blender", bool(b), b or "not found; install it (Fedora: sudo dnf install blender) or set BLENDER"),
        ("Wine", bool(shutil.which("wine")), shutil.which("wine") or "not found"),
        ("Wine prefix", prefix.is_dir(), str(prefix)),
        ("Wine Mono (for MwmBuilder)", (prefix / WINE_MONO).is_dir(), str(prefix / WINE_MONO)),
        ("Havok filter manager", (prefix / HAVOK_FILTER).is_file(), str(prefix / HAVOK_FILTER)),
        ("Mod SDK materials", bool(mats and mats.is_dir()), str(mats) if mats else "Mod SDK not found"),
    ]
    for name in DOWNLOADS:
        rows.append((f"cache: {name}", (CACHE / name).is_file(), "downloaded on first build"))
    if b and "flatpak" in b:
        rows[0] = ("Blender", False, f"{b}: a flatpak Blender cannot see the work folder reliably; use a native one")
    return rows


def fetch() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, (url, sha) in DOWNLOADS.items():
        dest = CACHE / name
        if not dest.is_file():
            print(f"downloading {url}")
            tmp = dest.with_suffix(dest.suffix + ".part")
            with urllib.request.urlopen(url, timeout=300) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            tmp.replace(dest)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        if digest != sha:
            raise Fail(f"{dest}: SHA-256 {digest} does not match the pinned {sha}; delete it and retry")
    if not (MWMBUILDER_DIR / "MwmBuilder.exe").is_file():
        with zipfile.ZipFile(CACHE / "StollieMWMBuilder_0.3.3.zip") as z:
            z.extractall(MWMBUILDER_DIR)


def known_materials(mats: Path) -> set[str]:
    names: set[str] = set()
    for xml in mats.glob("*.xml"):
        names.update(re.findall(r'<Material\s+Name="([^"]+)"', xml.read_text(encoding="utf-8", errors="replace")))
    return names


def run(cmd: list[str], cwd: Path, log: Path, env: dict | None = None, ok_codes=(0,)) -> str:
    print("  $ " + " ".join(str(c) for c in cmd))
    p = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, errors="replace")
    log.write_text(p.stdout)
    if p.returncode not in ok_codes:
        raise Fail(f"exit code {p.returncode}; output in {log}")
    return p.stdout


def write_xml(path: Path, name: str, materials: list[str]) -> None:
    # Same shape as SEUT's export_xml (export/seut_export_utils.py).
    model = ET.Element("Model", Name=name)
    for k, v in (("RescaleFactor", "1.0"), ("Centered", "false"), ("RescaleToLengthInMeters", "false")):
        ET.SubElement(model, "Parameter", Name=k).text = v
    for m in materials:
        ET.SubElement(model, "MaterialRef", Name=m)
    ET.indent(model)
    path.write_text(ET.tostring(model, encoding="unicode") + "\n", encoding="utf-8")


def build(blend: Path, name: str, out: Path, work: Path) -> Path:
    prefix = wine_prefix()
    mats = materials_dir()
    env = dict(os.environ, WINEPREFIX=str(prefix), WINEDEBUG="-all")

    # MwmBuilder needs a Models\ folder in the source path and writes the .mwm next to the FBX.
    src = work / "Models"
    hk = work / "collision"  # kept apart so MwmBuilder never sees the collision FBX
    for d in (src, hk, work / "out"):
        d.mkdir(parents=True, exist_ok=True)
    fbx, hkt_fbx, hkt = src / f"{name}.fbx", hk / f"{name}.hkt.fbx", hk / f"{name}.hkt"

    print("1/4 Blender export")
    script = work / "export.py"
    script.write_text(BLENDER_SCRIPT)
    report_path = work / "export.json"
    args = json.dumps({"fbx": str(fbx), "hkt_fbx": str(hkt_fbx), "report": str(report_path)})
    run([blender_exe(), "-b", "--factory-startup", str(blend), "--python", str(script), "--", args],
        work, work / "blender.log")
    if not report_path.is_file():
        raise Fail(f"Blender wrote no report; output in {work / 'blender.log'}")
    rep = json.loads(report_path.read_text())
    print(f"  visual: {', '.join(rep['visual']) or '-'}; collision: {', '.join(rep['collision']) or '-'}")
    for w in rep["warnings"]:
        print(f"  warning: {w}")
    if rep["placeholders"]:
        print(f"  placeholder diffuse image added for: {', '.join(rep['placeholders'])}")
    unknown = sorted(set(rep["materials"]) - known_materials(mats))
    if unknown:
        rep["errors"].append(f"not in the Mod SDK material library ({mats}): {', '.join(unknown)}; "
                             "name Blender materials after vanilla SE materials")
    if rep["errors"]:
        raise Fail("; ".join(rep["errors"]))
    if not fbx.is_file():
        raise Fail(f"no FBX written; output in {work / 'blender.log'}")

    if rep["collision"]:
        print("2/4 FBXImporter")
        run(["wine", str(CACHE / "FBXImporter.exe"), winpath(hkt_fbx), winpath(hkt)], hk, work / "fbximporter.log",
            env)
        if not hkt.is_file():
            raise Fail(f"FBXImporter wrote no .hkt; output in {work / 'fbximporter.log'}")
        print("3/4 Havok filter manager")
        out_text = run(["wine", str(prefix / HAVOK_FILTER), "-t", "-s", winpath(CACHE / "default.hko"),
                        "-p", winpath(hkt), winpath(hkt)], hk, work / "filter.log", env, ok_codes=(0, 1))
        m = re.search(r"Created (\d+) rigid bod\w*", out_text)
        if not m or m.group(1) == "0":
            raise Fail(f"Havok created no rigid bodies; output in {work / 'filter.log'}")
        print(f"  {m.group(0)}")
        shutil.copyfile(hkt, src / f"{name}.hkt")  # MwmBuilder embeds <Name>.hkt from next to the FBX
    else:
        print("2/4, 3/4 skipped: no collision objects (the model will have no collision)")

    print("4/4 MwmBuilder")
    write_xml(src / f"{name}.xml", name, rep["materials"])
    out_text = run(["wine", str(MWMBUILDER_DIR / "MwmBuilder.exe"), "/f", f"/s:{winpath(src)}", f"/m:{name}.fbx",
                    f"/o:{winpath(work / 'out')}", f"/x:{winpath(mats)}"], src, work / "mwmbuilder.log", env)
    for line in out_text.splitlines():
        if re.search(r"not found|error|exception", line, re.I):
            print(f"  mwmbuilder: {line.strip()}")
    mwm = src / f"{name}.mwm"
    if not mwm.is_file():
        raise Fail(f"MwmBuilder wrote no .mwm; output in {work / 'mwmbuilder.log'}")
    out.mkdir(parents=True, exist_ok=True)
    dest = out / mwm.name
    shutil.copyfile(mwm, dest)
    return dest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("blend", nargs="?", type=Path, help="the .blend to build")
    ap.add_argument("--out", type=Path, help="folder for the .mwm (inside the mod's Models/)")
    ap.add_argument("--name", help="model name, i.e. the .mwm file name (default: the .blend's name)")
    ap.add_argument("--keep", action="store_true", help="keep the work folder with the FBX, XML, .hkt and logs")
    ap.add_argument("--check", action="store_true", help="only report which prerequisites are present")
    a = ap.parse_args()

    rows = check_setup()
    if a.check:
        for what, ok, detail in rows:
            print(f"{'ok ' if ok else 'MISSING'}  {what}: {detail}")
        return 0 if all(ok for what, ok, _ in rows if not what.startswith("cache:")) else 2
    if not a.blend or not a.out:
        ap.error("give a .blend and --out (or --check)")
    if not a.blend.is_file():
        ap.error(f"{a.blend} not found")
    missing = [f"{w} ({d})" for w, ok, d in rows if not ok and not w.startswith("cache:")]
    if missing:
        print("missing setup, see --check and kb/model-pipeline.md:\n  " + "\n  ".join(missing), file=sys.stderr)
        return 2
    name = a.name or a.blend.stem
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        ap.error(f"model name {name!r}: use letters, digits, _ . - only")
    if "models" not in (p.lower() for p in a.out.resolve().parts):
        print(f"warning: {a.out} is not under a Models/ folder; the game expects .mwm files there", file=sys.stderr)

    try:
        fetch()
    except (OSError, Fail) as e:
        print(f"download failed: {e}", file=sys.stderr)
        return 2
    work = Path(tempfile.mkdtemp(prefix=f"mwm_build_{name}_"))
    try:
        dest = build(a.blend.resolve(), name, a.out, work)
    except Fail as e:
        print(f"FAILED: {e}\nwork folder kept: {work}", file=sys.stderr)
        return 1
    print(f"wrote {dest}")
    if a.keep:
        print(f"work folder: {work}")
    else:
        shutil.rmtree(work)
    return 0


if __name__ == "__main__":
    sys.exit(main())
