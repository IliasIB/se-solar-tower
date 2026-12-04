#!/usr/bin/env python3
"""Build a Space Engineers .mwm from a .blend on Linux, without SEUT (the Wine route in kb/model-pipeline.md).

Four steps, the same ones SEUT runs on Windows:

  1. Blender (headless) exports each model's visible meshes and empties to <Model>.fbx and its collision meshes
     to <Model>.hkt.fbx
  2. FBXImporter.exe (Wine) turns each <Model>.hkt.fbx into a raw <Model>.hkt
  3. Havok's hctStandAloneFilterManager.exe (Wine) makes the final <Model>.hkt (rigid bodies)
  4. MwmBuilder.exe (Wine, on Wine Mono) builds every <Model>.mwm from its FBX, an XML and the .hkt, in one run

What the .blend must look like:
  - Models: top-level collections named like SEUT's: Main -> <Name>.mwm, LOD1, LOD2, … -> <Name>_LOD1.mwm, …,
    BS1, BS2, … (build stages) -> <Name>_BS1.mwm, …, and "BS1 LOD1" … -> <Name>_BS1_LOD1.mwm. Text after the role
    and a space is ignored ("LOD1 far" is LOD1). Each LOD collection needs a custom property lod_distance (metres,
    increasing). Without a Main collection the whole scene is the main model.
  - Visual meshes: every mesh object of the model that has no rigid body and is not hidden from render.
  - Collision: every mesh object with a Blender rigid body (Physics tab). Its shape (Box, Sphere, Capsule,
    Cylinder, Convex Hull, Mesh), mass, friction, restitution and margin are passed to Havok. At most 10 per model,
    no Compound shape, none in LODs. A build stage without its own gets the main model's collision (as SEUT does).
  - Empties become dummies, with their custom properties. A subpart is an empty named subpart_<X> with a text
    custom property file = the subpart's model name without .mwm, in the same folder as this model. Build the
    subpart from its own .blend with --subpart. A .NNN suffix on an empty's name is dropped in the export.
    Interaction areas and conveyor ports are empties named detector_… (kb/assets.md#dummies-the-game-reads); an
    empty's scale is its box size. A mesh named <x>_section is a section a highlight property can name; MwmBuilder
    only reads sections under one root object, so then parent everything to one root mesh and the sections
    directly to it (checked).
  - Materials: each material is named after a vanilla SE material (e.g. PaintedMetal_Darker) and becomes a
    <MaterialRef>; names are checked against the Mod SDK's material library. Any other material is a custom
    material, an inline <Material>: its textures are Image Texture nodes named CM, NG, ADD, ALPHAMASK (SEUT) or
    whose image files end in _cm, _ng, _add, _alphamask. A .dds inside a Textures/ folder is used as it is; other
    images are converted with the game's texconv (Wine) into --textures. Technique: a custom property technique
    on the material (default ALPHA_MASKED with an alphamask, else MESH). Materials without an Image Texture node
    on Base Color get a placeholder one in the export (MwmBuilder drops materials that have no diffuse texture);
    the .blend is never saved.
  - Mountpoints: a top-level collection named MountPoints (or SEUT's "Mountpoints (…)") holds flat meshes, each
    a rectangle lying on one outer face of the block (a plane is enough). They are not exported; the tool prints
    the <MountPoints> for the block definition, with the block's <Size> taken from the main model's bounding box
    (which must be centred on the origin) and --grid. Custom properties Default, Enabled, ExclusionMask,
    PropertiesMask, PressurizedWhenOpen, PressurizedWhenClosed, CouplingTag, AllowCouplingWithItself become the
    attributes of the same name (kb/sbc.md#mountpoints). A top-level collection "MountPoints BS<n>" holds the whole
    set the block has at build stage n (it may be empty); a stage without one keeps the previous stage's set, as the
    game does. The tool prints the <MountPointOverrides> for the sides that change; a side that becomes empty gets
    one disabled zero-size mountpoint.
  - Mirroring: for a block (not --subpart) the tool works out MirroringX/Y/Z from the main model's surface: the
    rotation that best makes it look like its mirror image across each axis (kb/sbc.md#mirroring). It warns when
    none does well; such a block needs a mirrored variant named in <MirroringBlock>.
  - Icon (--icon X.dds or X.png): the main model rendered with Blender (Cycles, CPU) the way vanilla icons look
    (kb/assets.md#textures): front-left, about 20 degrees up, transparent, 128 px (rendered at 4x and averaged
    down, which removes render noise), written as BC7 with mips.
    Vanilla materials get the game's _cm/_ng/_add/_alphamask textures (alpha masks cut out decals and grating) (converted to PNG once into tools/.cache/), paintable
    parts a grey paint; other materials render as set up in the .blend. --icon-only skips the model build.
  - Starter definition (--sbc X.sbc --like <vanilla SubtypeId>): a new .sbc holding that vanilla block (same block
    type as yours) with SubtypeId (= --name), DisplayName, Model, Icon, CubeSize, Size, ModelOffset, MountPoints,
    BuildProgressModels, BlockPairName and MirroringX/Y/Z from the model; elements of the vanilla model (Center,
    armor Skeleton/CubeDefinition, DLC, MirroringBlock, …) removed. Components, build time, PCU and the type's own
    values stay vanilla's; the tool lists what to check. An existing file is never overwritten.
  - Size: 1 Blender unit = 1 m. A large-grid block is 2.5 m (--grid small: 0.5 m). Up to a tenth of a cell beyond
    a whole number still counts as that number (vanilla models overhang a little).
  - Hidden collections (outliner eye) are exported too.
  - After building, each .mwm's normals are checked: a mesh part whose normals mostly face away from their
    triangles is reported (MwmBuilder sometimes reverses them, kb/model-pipeline/mwmbuilder.md).

Needs: Blender (native, not flatpak), Wine, the framework's Wine prefix with Wine Mono and Havok Content Tools
2013 installed (setup: kb/model-pipeline/wine.md), and the
Space Engineers Mod SDK. MwmBuilder, FBXImporter.exe and SEUT's default.hko are downloaded once into tools/.cache/
(pinned versions, SHA-256 checked).

Usage:
    python3 tools/mwm_build.py --check                         # what is installed, what is missing
    python3 tools/mwm_build.py art/Box.blend --out MyMod/Content/Models/Cubes/Large
    python3 tools/mwm_build.py art/Box.blend --name ABC_LG_Box --out … --keep   # keep the work folder
    python3 tools/mwm_build.py art/Door.blend --name ABC_LG_Door_Leaf --subpart --out …
    python3 tools/mwm_build.py art/Box.blend --out … --textures MyMod/Content/Textures/Models/ABC  # custom materials
    python3 tools/mwm_build.py art/Box.blend --out … --icon MyMod/Content/Textures/GUI/Icons/ABC_Box.dds
    python3 tools/mwm_build.py art/Box.blend --icon /tmp/box.png --icon-only    # just look at the icon
    python3 tools/mwm_build.py art/Box.blend --name ABC_LG_Box --out … --icon … \
        --sbc MyMod/Content/Data/CubeBlocks/ABC_LG_Box.sbc --like LargeBlockSmallContainer   # first build of a block

Writes: the .mwm files into --out, converted .dds files into --textures (overwriting those of the same name), the icon
to --icon, a new starter .sbc to --sbc, and prints the BuildProgressModels for
the block definition when there are build stages, and its Size, MirroringX/Y/Z and (with a MountPoints
collection) MountPoints; a work folder in the system temp dir (deleted
unless --keep or the build fails), and the downloads in tools/.cache/. Exit code 0 = .mwm written, 1 = a step
failed, 2 = bad usage or missing setup. Environment: SE_WINE_PREFIX (default ~/.local/share/se-modding/wine),
BLENDER (default: blender on PATH). Standard library only.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbc_find  # noqa: E402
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
import bpy, json, re, sys
from mathutils import Matrix, Vector
a = json.loads(sys.argv[sys.argv.index("--") + 1])
report = {"models": [], "placeholders": [], "material_info": {}, "errors": [], "warnings": []}
err, warn = report["errors"].append, report["warnings"].append
SHAPES = {"CONVEX_HULL": "Hull", "BOX": "Box", "SPHERE": "Sphere", "CYLINDER": "Cylinder",
          "CAPSULE": "Capsule", "MESH": "Mesh", "CONE": "Hull"}  # SEUT: export/seut_custom_fbx_exporter.py
SECTION_RE = re.compile(r"^.+_section")  # MwmBuilder: ^(?<prefix>.+)_section_?(?<suffix>.*)$
scene = bpy.context.scene

# Which objects make which model. Top-level collections named Main, LOD<n>, BS<n> and BS<n> LOD<m> (SEUT's
# collection names) each make one model; without a Main collection the whole scene is the main model.
# Key: (build stage, LOD); 0 = none.
ROLE = re.compile(r"^(?:(main)|lod(\d+)|bs(\d+)(?:[ _]lod(\d+))?)(?=$|[\s(])", re.I)
# SEUT: "Mountpoints (<SubtypeId>)"; "MountPoints BS<n>": the mountpoints the block has at build stage n.
MOUNT = re.compile(r"^mount ?points?(?:[ _]bs(\d+))?(?=$|[\s(])", re.I)
groups, lod_cols, unnamed = {}, {}, []
mp_cols = [c for c in scene.collection.children if MOUNT.match(c.name)]
mp_stage = {}  # collection -> build stage (0 = the built block)
for c in mp_cols:
    n = int(MOUNT.match(c.name).group(1) or 0)
    if n in mp_stage.values():
        err(f"more than one mountpoint collection for {'build stage ' + str(n) if n else 'the block'}: "
            f"{', '.join(x.name for x in mp_stage if mp_stage[x] == n)}, {c.name}")
    mp_stage[c] = n
mp_objs = {o: mp_stage[c] for c in mp_cols for o in c.all_objects}
for c in scene.collection.children:
    if c in mp_cols:
        continue
    m = ROLE.match(c.name)
    if not m:
        unnamed.append(c.name)
        continue
    if c.hide_render:
        warn(f"collection {c.name!r} is disabled in renders; skipped")
        continue
    key = (0, 0) if m.group(1) else (0, int(m.group(2))) if m.group(2) else (int(m.group(3)), int(m.group(4) or 0))
    if key in groups:
        err(f"collections {groups[key][0]!r} and {c.name!r} make the same model")
        continue
    groups[key] = (c.name, list(c.all_objects))
    if key[1]:
        lod_cols[key] = c
if not groups:
    groups[(0, 0)] = ("scene", [o for o in scene.objects if o not in mp_objs])
elif (0, 0) not in groups:
    err("LOD/BS collections need a Main collection for the main model")
else:
    loose = [o.name for o in scene.collection.objects]
    if loose:
        warn(f"objects outside the Main/LOD/BS collections are ignored: {', '.join(loose)}")
    for n in unnamed:
        warn(f"collection {n!r} ignored (not Main, LOD<n>, BS<n>, BS<n> LOD<m> or MountPoints)")

# Build stages and LODs must be numbered 1, 2, … without gaps; each LOD needs an increasing lod_distance (metres,
# a custom property on its collection, as SEUT names it).
stages = sorted({bs for bs, lod in groups if bs})
if stages != list(range(1, len(stages) + 1)):
    err(f"build stages must be BS1, BS2, … without gaps; found {', '.join(f'BS{n}' for n in stages)}")
lods_of = {}
for bs, lod in sorted(groups):
    if lod:
        if (bs, 0) not in groups:
            err(f"collection {groups[(bs, lod)][0]!r} has no BS{bs} collection to be a LOD of")
        lods_of.setdefault(bs, []).append(lod)
lod_distance = {}
for bs, lods in lods_of.items():
    if lods != list(range(1, len(lods) + 1)):
        err(f"LODs of {'BS%d' % bs if bs else 'Main'} must be LOD1, LOD2, … without gaps")
    last = 0.0
    for lod in lods:
        c = lod_cols[(bs, lod)]
        d = c.get("lod_distance")
        if not isinstance(d, (int, float)) or d <= last:
            err(f"collection {c.name!r}: needs a custom property lod_distance (metres), larger than the previous "
                f"LOD's ({last:g})")
            continue
        lod_distance[(bs, lod)] = float(d)
        last = float(d)

def model_name(bs, lod):
    return a["name"] + (f"_BS{bs}" if bs else "") + (f"_LOD{lod}" if lod else "")

def has_diffuse_image(mat):
    return any(l.from_node.type == "TEX_IMAGE" and l.to_socket.name == "Base Color" for l in mat.node_tree.links)

TEX_SLOTS = ("cm", "ng", "add", "alphamask")
def texture_images(m):
    # A material's own textures: Image Texture nodes named or labelled CM, NG, ADD, ALPHAMASK (SEUT's node names),
    # or whose image file name ends in _cm, _ng, _add, _alphamask. Read before any placeholder is added.
    found = {}
    for n in (m.node_tree.nodes if m.node_tree else []):
        if n.type != "TEX_IMAGE" or n.image is None or not n.image.filepath:
            continue
        slot = next((k.lower() for k in (n.name, n.label) if k.lower() in TEX_SLOTS), None)
        if slot is None:
            stem = re.sub(r"\.[^.]*$", "", bpy.path.basename(n.image.filepath)).lower()
            hit = re.search(r"_(cm|ng|add|alphamask)$", stem)
            slot = hit.group(1) if hit else None
        if slot:
            found[slot] = bpy.path.abspath(n.image.filepath)
    return found

patched = set()
def ensure_diffuse(m):
    # MwmBuilder drops materials without a diffuse texture (kb/model-pipeline/mwmbuilder.md).
    if m.name in patched:
        return
    patched.add(m.name)
    if m.node_tree is None:
        m.use_nodes = True
    if has_diffuse_image(m):
        return
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if "Base Color" in n.inputs), None) or nt.nodes.new("ShaderNodeBsdfPrincipled")
    img = bpy.data.images.new(m.name + "_cm", 4, 4)
    img.source = "FILE"
    img.filepath = m.name + "_cm.dds"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    report["placeholders"].append(m.name)

models = []
for (bs, lod), (col, objs) in sorted(groups.items()):
    name = model_name(bs, lod)
    visual = [o for o in objs if o.type == "MESH" and o.rigid_body is None and not o.hide_render]
    collision = [o for o in objs if o.type == "MESH" and o.rigid_body is not None]
    empties = [o for o in objs if o.type == "EMPTY" and not o.hide_render]
    if not visual:
        err(f"{name} ({col}): no visual mesh (every mesh has a rigid body or is hidden from render)")
    if lod and collision:
        err(f"{name} ({col}): a LOD has no collision; remove the rigid bodies "
            f"{', '.join(o.name for o in collision)}")
        collision = []
    if len(collision) > 10:
        err(f"{name}: {len(collision)} collision objects; Havok takes at most 10 (join some)")
    materials = []
    for o in visual:
        if not o.material_slots or any(s.material is None for s in o.material_slots):
            err(f"{o.name}: a face without material (every slot needs a vanilla material)")
        for s in o.material_slots:
            if s.material is not None and s.material.name not in materials:
                materials.append(s.material.name)
                if s.material.name not in report["material_info"]:
                    t = s.material.get("technique")
                    report["material_info"][s.material.name] = {"textures": texture_images(s.material),
                                                                "technique": t if isinstance(t, str) else None}
                ensure_diffuse(s.material)
    for e in empties:
        base = re.sub(r"\.\d{3}$", "", e.name)
        if base.lower().startswith("subpart_"):
            f = e.get("file")
            if not isinstance(f, str) or not f:
                err(f"{e.name}: a subpart_ empty needs a text custom property 'file' (the subpart's model name)")
            elif f.lower().endswith(".mwm"):
                err(f"{e.name}: 'file' is the model name without .mwm (the game adds it)")
    # MwmBuilder makes a section (what a dummy's highlight names) only of a node called <x>_section… that is a
    # direct child of the FBX's first top-level node (kb/model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts).
    # With one root object the order of top-level nodes does not matter.
    exported = visual + empties
    sections = [o for o in visual if SECTION_RE.match(o.name)]
    if sections:
        roots = [o for o in exported if o.parent not in exported]
        if len(roots) != 1:
            err(f"{name}: has _section meshes ({', '.join(o.name for o in sections)}) but {len(roots)} top-level "
                f"objects ({', '.join(o.name for o in roots)}); MwmBuilder reads sections only under one root "
                f"object: parent the model's meshes and empties to one root mesh (as SEUT does)")
        else:
            for o in sections:
                if o.parent is not roots[0]:
                    err(f"{o.name}: a _section mesh must be a direct child of the root object {roots[0].name}")
    section_names = {o.name for o in sections}
    for e in empties:
        h = e.get("highlight")
        if isinstance(h, str):
            missing = [s for s in h.split(";") if s and s not in section_names]
            if missing:
                warn(f"{e.name}: highlight names {', '.join(missing)}, not a _section mesh of {name}; "
                     f"nothing will light up")
    for o in collision:
        rb = o.rigid_body
        if rb.collision_shape == "COMPOUND":
            err(f"{o.name}: Compound collision shape is not supported")
        if rb.collision_shape == "CONE":
            warn(f"{o.name}: Cone is not a Havok shape; exported as Hull")
        if o.modifiers:
            warn(f"{o.name}: has modifiers; SEUT requires them applied (the export applies them)")
        o["hkTypeRigidBody"] = "hkRigidBody"
        o["mass"] = float(rb.mass)
        o["friction"] = float(rb.friction)
        o["restitution"] = float(rb.restitution)
        o["hkTypeShape"] = "hkShape"
        o["shapeType"] = SHAPES.get(rb.collision_shape, rb.collision_shape)
        if rb.use_margin:
            o["extraRadius"] = float(rb.collision_margin)
    models.append(dict(name=name, bs=bs, lod=lod, collection=col, visual=visual, collision=collision,
                       empties=empties, materials=materials,
                       lods=[lod_distance.get((bs, n)) for n in lods_of.get(bs, [])] if not lod else []))

# Mountpoints: each mesh in the MountPoints collection is a flat rectangle on a face of the block. The side and
# coordinates are worked out outside Blender (mountpoints() in mwm_build.py); here only world positions.
report["mountpoints"] = []
report["mountpoint_stages"] = sorted(mp_stage.values())
for o in sorted(mp_objs, key=lambda o: o.name):
    if o.type != "MESH":
        continue
    mw = o.matrix_world
    props = {k: (v if isinstance(v, (bool, int, float, str)) else str(v)) for k, v in o.items()}
    report["mountpoints"].append({"name": o.name, "verts": [list(mw @ v.co) for v in o.data.vertices],
                                  "props": props, "stage": mp_objs[o]})
main = next((m for m in models if m["bs"] == 0 and m["lod"] == 0), None)
if main and main["visual"]:
    pts = [o.matrix_world @ Vector(c) for o in main["visual"] for c in o.bound_box]
    report["main_bounds"] = [[min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]]
    # Triangles with their material, modifiers applied, for working out the block's mirroring.
    deps = bpy.context.evaluated_depsgraph_get()
    tris = []
    for o in main["visual"]:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        me.calc_loop_triangles()
        mw = o.matrix_world
        names = [s.material.name if s.material else None for s in eo.material_slots]
        for lt in me.loop_triangles:
            mat = names[lt.material_index] if lt.material_index < len(names) else None
            tris.append([mat] + [list(mw @ me.vertices[i].co) for i in lt.vertices])
        eo.to_mesh_clear()
    report["main_tris"] = tris

# Export settings from SEUT (export/seut_export_utils.py, export_to_fbxfile), except the scale: with the stock
# exporter 0.01 gives true size (kb/model-pipeline/mwmbuilder.md). A subpart model is exported with
# forward -Z, as SEUT does for subpart scenes.
common = dict(use_selection=True, global_scale=0.01, apply_scale_options="FBX_SCALE_NONE",
              axis_forward="-Z" if a["subpart"] else "Z", axis_up="Y", mesh_smooth_type="OFF", use_subsurf=False,
              use_mesh_modifiers=True, use_mesh_edges=False, use_tspace=False, add_leaf_bones=False, bake_anim=False,
              path_mode="AUTO", embed_textures=False, use_custom_props=True)

for lc in [bpy.context.view_layer.layer_collection]:
    stack = [lc]
    while stack:  # every collection selectable, so that use_selection can pick any object
        l = stack.pop()
        l.exclude = False
        l.hide_viewport = False  # the eye in the outliner: objects under it cannot be selected either
        l.collection.hide_viewport = False
        l.collection.hide_select = False
        stack.extend(l.children)
bpy.context.view_layer.update()

def export(objs, path, havok):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.hide_select = False
        o.hide_set(False)
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, object_types={"MESH"} if havok else {"MESH", "EMPTY"},
                             bake_space_transform=havok, **common)

def export_visual(m):
    # Blender object names are unique per file, so the same dummy in Main and a BS is "subpart_x" and
    # "subpart_x.001". The .NNN suffix is dropped for the export (SEUT does the same); names are swapped back after.
    renames = []
    for e in m["empties"]:
        base = re.sub(r"\.\d{3}$", "", e.name)
        if base != e.name:
            other = bpy.data.objects.get(base)
            old = e.name
            if other is not None:
                other.name = base + "__mwm_build_tmp"
            e.name = base
            renames.append((e, old, other, base))
    try:
        export(m["visual"] + m["empties"], f'{a["src"]}/{m["name"]}.fbx', False)
    finally:
        for e, old, other, base in reversed(renames):
            e.name = old
            if other is not None:
                other.name = base

def bake_world_into_mesh(objs):
    # The game keeps only the shapes of a .hkt and drops each rigid body's transform (MyModel loads it with
    # HkShapeLoader.LoadShapesListFromBuffer), so every offset and rotation must be in the vertices
    # (kb/model-pipeline/collision.md). Each object goes to the origin with its world transform baked
    # into a copy of its mesh; bake_space_transform then puts the vertices into SE axes.
    world = {o.name: o.matrix_world.copy() for o in objs}
    for o in objs:
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(world[o.name])
        o.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()

if not report["errors"]:
    for m in models:  # all visual exports first: baking collision moves objects that may be parents
        export_visual(m)
    for m in models:
        if m["collision"]:
            bake_world_into_mesh(m["collision"])
            export(m["collision"], f'{a["hk"]}/{m["name"]}.hkt.fbx', True)
for m in models:
    report["models"].append(dict(name=m["name"], bs=m["bs"], lod=m["lod"], collection=m["collection"],
                                 visual=[o.name for o in m["visual"]], collision=[o.name for o in m["collision"]],
                                 empties=[o.name for o in m["empties"]], materials=m["materials"], lods=m["lods"]))
with open(a["report"], "w") as f:
    json.dump(report, f)
'''

ICON_SCRIPT = r'''
import bpy, json, math, sys
from mathutils import Vector
a = json.loads(sys.argv[sys.argv.index("--") + 1])
scene = bpy.context.scene
keep = set(a["objects"])
stack = [bpy.context.view_layer.layer_collection]
while stack:  # every collection rendered; then only the main model's visual meshes
    l = stack.pop()
    l.exclude = False
    l.collection.hide_render = False
    stack.extend(l.children)
for o in scene.objects:
    o.hide_render = o.name not in keep
objs = [o for o in scene.objects if o.name in keep]

def image(path, data):
    im = bpy.data.images.load(path, check_existing=True)
    im.alpha_mode = "CHANNEL_PACKED"  # alpha is data (metalness, gloss), not transparency
    if data:
        im.colorspace_settings.name = "Non-Color"
    return im

# Vanilla materials: colour and metalness from _cm (RGB, A), roughness = 1 - gloss (_ng A), ambient occlusion from
# _add R (kb/assets.md#textures). Other materials render as they are set up in the .blend.
for name, tex in a["textures"].items():
    m = bpy.data.materials.get(name)
    if m is None:
        continue
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    color = None
    if "cm" in tex:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = image(tex["cm"], False)
        color = n.outputs["Color"]
        nt.links.new(n.outputs["Alpha"], bsdf.inputs["Metallic"])
    if "add" in tex and color is not None:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = image(tex["add"], True)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(n.outputs["Color"], sep.inputs["Color"])
        ao = nt.nodes.new("ShaderNodeVectorMath")
        ao.operation = "SCALE"
        nt.links.new(color, ao.inputs[0])
        nt.links.new(sep.outputs["Red"], ao.inputs["Scale"])
        color = ao.outputs["Vector"]
        # Paintable parts (_add alpha) get a grey paint: colour * (1 - A + A * paint), as the game tints them with
        # the player's colour (approximation for the icon).
        an = nt.nodes.new("ShaderNodeMath")
        an.operation = "MULTIPLY_ADD"
        nt.links.new(n.outputs["Alpha"], an.inputs[0])
        an.inputs[1].default_value = a["paint"] - 1.0
        an.inputs[2].default_value = 1.0
        paint = nt.nodes.new("ShaderNodeVectorMath")
        paint.operation = "SCALE"
        nt.links.new(color, paint.inputs[0])
        nt.links.new(an.outputs["Value"], paint.inputs["Scale"])
        color = paint.outputs["Vector"]
    if color is not None:
        nt.links.new(color, bsdf.inputs["Base Color"])
    if "alpha" in tex:
        # Decals (DECAL_CUTOUT) and ALPHA_MASKED materials: cut out where the alpha mask is below one half
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = image(tex["alpha"], True)
        cut = nt.nodes.new("ShaderNodeMath")
        cut.operation = "GREATER_THAN"
        cut.inputs[1].default_value = 0.5
        nt.links.new(n.outputs["Color"], cut.inputs[0])
        nt.links.new(cut.outputs["Value"], bsdf.inputs["Alpha"])
    if "ng" in tex:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = image(tex["ng"], True)
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(n.outputs["Alpha"], inv.inputs[1])
        nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])

# Camera: the vanilla icon view, from the block's front-left and above (Blender -Y is Front, +X is Left), framed
# on the model's vertices.
pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
centre = (lo + hi) / 2
view = Vector(a["view"]).normalized()
cd = bpy.data.cameras.new("IconCamera")
cd.lens = a["lens"]
cam = bpy.data.objects.new("IconCamera", cd)
scene.collection.objects.link(cam)
scene.camera = cam
cam.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
fwd = -view
right = fwd.cross(Vector((0, 0, 1))).normalized()
up = right.cross(fwd)
half = math.tan(cd.angle / 2)

def proj(d):
    cp = centre + view * d
    out = []
    for p in pts:
        v = p - cp
        z = v.dot(fwd)
        if z <= 1e-6:
            return None
        out.append((v.dot(right) / z, v.dot(up) / z))
    return out

def fits(d):
    xy = proj(d)
    if xy is None:
        return False
    xs, ys = [x for x, y in xy], [y for x, y in xy]
    return max(max(xs) - min(xs), max(ys) - min(ys)) <= 2 * half * a["fill"]

near, far = 0.01, 10000.0
for _ in range(80):
    mid = (near + far) / 2
    near, far = (near, mid) if fits(mid) else (mid, far)
cam.location = centre + view * far
xy = proj(far)
xs, ys = [x for x, y in xy], [y for x, y in xy]
cd.shift_x = (max(xs) + min(xs)) / 2 / (2 * half)  # centre the model in the frame
cd.shift_y = (max(ys) + min(ys)) / 2 / (2 * half)
cd.clip_end = far * 10

# Light: surroundings light above and dark below (so metal shows a gradient, not a flat grey), a key light from
# the upper front-left and a weaker one from the back right.
world = bpy.data.worlds.new("IconWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
bg = wn.get("Background")
tc = wn.new("ShaderNodeTexCoord")
sep = wn.new("ShaderNodeSeparateXYZ")
ramp = wn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.35
ramp.color_ramp.elements[0].color = (0.08, 0.08, 0.09, 1)
ramp.color_ramp.elements[1].position = 0.75
ramp.color_ramp.elements[1].color = (0.9, 0.9, 0.92, 1)
mr = wn.new("ShaderNodeMapRange")  # direction z from -1..1 to 0..1
mr.inputs["From Min"].default_value = -1.0
world.node_tree.links.new(tc.outputs["Generated"], sep.inputs[0])
world.node_tree.links.new(sep.outputs["Z"], mr.inputs["Value"])
world.node_tree.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
world.node_tree.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = a["light"]
for nm, rot, energy in (("Key", (math.radians(50), 0, math.radians(-150)), 3.0),
                        ("Fill", (math.radians(60), 0, math.radians(40)), 1.0)):
    ld = bpy.data.lights.new(nm, "SUN")
    ld.energy = energy
    lo_ = bpy.data.objects.new(nm, ld)
    lo_.rotation_euler = rot
    scene.collection.objects.link(lo_)

r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = a["samples"]
scene.cycles.use_denoising = False
r.film_transparent = True
ss = a["supersample"]
r.resolution_x = r.resolution_y = a["size"] * ss
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
try:
    scene.view_settings.view_transform = "Standard"
except TypeError:
    pass
big = a["png"] + ".big.png"
r.filepath = big
bpy.ops.render.render(write_still=True)

# Supersampling: average each ss x ss block, alpha premultiplied so the transparent background leaves no dark
# fringe. Removes the per-pixel noise and texture aliasing a render at the final size has.
import numpy as np
im = bpy.data.images.load(big)
n = a["size"]
px = np.array(im.pixels[:], dtype=np.float32).reshape(n * ss, n * ss, 4)
px[..., :3] *= px[..., 3:4]
px = px.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
alpha = px[..., 3:4]
px[..., :3] = np.where(alpha > 1e-6, px[..., :3] / np.maximum(alpha, 1e-6), 0)
out = bpy.data.images.new("Icon", n, n, alpha=True)
out.pixels[:] = px.ravel()
out.filepath_raw = a["png"]
out.file_format = "PNG"
out.save()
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


# Texture slot -> (XML parameter, texconv format, sRGB). Formats: kb/assets.md#textures.
TEXTURES = {
    "cm": ("ColorMetalTexture", "BC7_UNORM_SRGB", True),
    "ng": ("NormalGlossTexture", "BC7_UNORM", False),
    "add": ("AddMapsTexture", "BC7_UNORM_SRGB", True),
    "alphamask": ("AlphamaskTexture", "BC4_UNORM", False),
}


def known_techniques(mats: Path) -> set[str]:
    names: set[str] = set()
    for xml in mats.glob("*.xml"):
        names.update(re.findall(r'<Parameter Name="Technique">([A-Z_]+)<',
                                xml.read_text(encoding="utf-8", errors="replace")))
    return names


def textures_rel(path: Path) -> list[str] | None:
    """A path from its last Textures/ part on, or None."""
    parts = path.resolve().parts
    idx = [i for i, p in enumerate(parts) if p.lower() == "textures"]
    return list(parts[idx[-1]:]) if idx else None


def custom_materials(info: dict, names: set[str], lib: set[str], mats: Path, textures_out: Path | None,
                     work: Path, env: dict) -> tuple[dict, list[str]]:
    """{material: {"Technique": …, "ColorMetalTexture": "Textures\\…\\x_cm.dds", …}} for every material that is
    not in the Mod SDK library, converting non-.dds images with texconv into textures_out; and the errors."""
    out, errors, techniques = {}, [], known_techniques(mats)
    texconv = None
    for name in sorted(names - lib):
        tex = info.get(name, {}).get("textures") or {}
        if not tex:
            errors.append(f"{name}: not in the Mod SDK material library ({mats}) and has no texture images; name it "
                          "after a vanilla material, or give it Image Texture nodes (CM, NG, ADD, ALPHAMASK)")
            continue
        technique = (info[name].get("technique") or ("ALPHA_MASKED" if "alphamask" in tex else "MESH")).upper()
        if technique not in techniques:
            errors.append(f"{name}: technique {technique!r} is not one the vanilla materials use "
                          f"({', '.join(sorted(techniques))})")
        params = {"Technique": technique}
        for slot, src in sorted(tex.items(), key=lambda kv: list(TEXTURES).index(kv[0])):
            key, fmt, srgb = TEXTURES[slot]
            src = Path(src)
            if not src.is_file():
                errors.append(f"{name}: {slot} image {src} not found")
                continue
            if src.suffix.lower() == ".dds":
                rel = textures_rel(src)
                if rel is None:
                    errors.append(f"{name}: {src} is a .dds outside a Textures/ folder; the game would not find it")
                    continue
            else:
                if textures_out is None:
                    errors.append(f"{name}: {src.name} needs converting to .dds; give --textures <mod>/…/Textures/…")
                    continue
                if texconv is None:
                    tools = se_paths.find().get("game_tools")
                    texconv = tools / "TexturePacking/Tools/texconv.exe" if tools else None
                    if texconv is None or not texconv.is_file():
                        raise Fail("texconv.exe not found in the game's Tools folder (kb/model-pipeline/"
                                   "textures-audio.md)")
                textures_out.mkdir(parents=True, exist_ok=True)
                print(f"  texconv: {src.name} -> {fmt}")
                cmd = ["wine", str(texconv), "-nogpu", "-ft", "DDS", "-f", fmt, "-y", "-o", winpath(textures_out)]
                if slot != "alphamask":
                    cmd.insert(-2, "-sepalpha")
                if srgb:
                    cmd.insert(-2, "-sRGB")
                run(cmd + [winpath(src)], work, work / f"texconv_{src.stem}.log", env)
                dds = textures_out / f"{src.stem}.dds"
                upper = textures_out / f"{src.stem}.DDS"  # texconv writes an upper-case extension
                if upper.is_file():
                    upper.replace(dds)
                if not dds.is_file():
                    raise Fail(f"texconv wrote no {dds.name}; output in {work / f'texconv_{src.stem}.log'}")
                rel = textures_rel(dds)
            params[key] = "\\".join(rel)
        out[name] = params
    return out, errors


def write_xml(path: Path, name: str, materials: list[str], lods: list[tuple[float, str]],
              custom: dict | None = None) -> None:
    # Same shape as SEUT's export_xml (export/seut_export_utils.py): a library material is a <MaterialRef>, any
    # other an inline <Material> with its parameters, as in the Mod SDK's material files. LOD entries as in the Mod
    # SDK's model XMLs.
    model = ET.Element("Model", Name=name)
    for k, v in (("RescaleFactor", "1.0"), ("Centered", "false"), ("RescaleToLengthInMeters", "false")):
        ET.SubElement(model, "Parameter", Name=k).text = v
    for m in materials:
        if custom and m in custom:
            mat = ET.SubElement(model, "Material", Name=m)
            for k, v in custom[m].items():
                ET.SubElement(mat, "Parameter", Name=k).text = v
        else:
            ET.SubElement(model, "MaterialRef", Name=m)
    for distance, ref in lods:
        lod = ET.SubElement(model, "LOD", Distance=f"{distance:g}")
        ET.SubElement(lod, "Model").text = ref
    ET.indent(model)
    path.write_text(ET.tostring(model, encoding="unicode") + "\n", encoding="utf-8")


def models_rel(out: Path) -> list[str] | None:
    """The --out folder from its last Models/ part on, e.g. ['Models', 'Cubes', 'Large'], or None."""
    parts = out.resolve().parts
    idx = [i for i, p in enumerate(parts) if p.lower() == "models"]
    return list(parts[idx[-1]:]) if idx else None


def build_progress_snippet(rel: list[str], name: str, stages: int, overrides: dict | None = None) -> str:
    # Even steps, the last one 1.00, like SEUT's export_sbc and the vanilla definitions (0.33, 0.66, 1.00).
    lines = ["<BuildProgressModels>"]
    for n in range(1, stages + 1):
        bound = 1.0 if n == stages else int(n / stages * 100) / 100
        model = f'<Model BuildPercentUpperBound="{bound:.2f}" File="{chr(92).join(rel)}\\{name}_BS{n}.mwm"'
        mps = (overrides or {}).get(n)
        if not mps:
            lines.append(f"    {model} />")
            continue
        lines += [f"    {model}>", "        <MountPointOverrides>"]
        lines += ["            <MountPoint " + " ".join(f'{k}="{v}"' for k, v in a.items()) + " />" for a in mps]
        lines += ["        </MountPointOverrides>", "    </Model>"]
    lines.append("</BuildProgressModels>")
    return "\n".join(lines)


GRID = {"large": 2.5, "small": 0.5}

# How the game places a <MountPoint> (decompiled Sandbox.Game.dll, MyCubeBlockDefinition.TransformMountPointPosition
# with m_mountPointTransforms and m_mountPointWallOffsets, worked out for each side; kb/sbc.md#mountpoints): in
# block space, in cells, origin at the block's minimum corner, axes those of the model (+X right, +Y up, +Z back),
# the point (x, y) of a side lies at origin * Size + x * ex + y * ey. Side: (origin, ex, ey, axis, at the max end).
MP_SIDES = {
    "Right":  ((1, 0, 1), (0, 0, -1), (0, 1, 0), 0, True),
    "Left":   ((0, 0, 0), (0, 0, 1), (0, 1, 0), 0, False),
    "Top":    ((0, 1, 1), (1, 0, 0), (0, 0, -1), 1, True),
    "Bottom": ((0, 0, 0), (1, 0, 0), (0, 0, 1), 1, False),
    "Front":  ((1, 0, 0), (-1, 0, 0), (0, 1, 0), 2, False),
    "Back":   ((0, 0, 1), (1, 0, 0), (0, 1, 0), 2, True),
}
MP_ATTRS = {"default": "Default", "enabled": "Enabled", "exclusionmask": "ExclusionMask",
            "propertiesmask": "PropertiesMask", "pressurizedwhenopen": "PressurizedWhenOpen",
            "pressurizedwhenclosed": "PressurizedWhenClosed", "couplingtag": "CouplingTag",
            "allowcouplingwithitself": "AllowCouplingWithItself"}


def blender_to_model(v) -> tuple[float, float, float]:
    """Blender world coordinates to model space as mwm_build exports it: Blender +X/+Z/-Y are the block's
    Left/Up/Front, i.e. model -X/+Y/-Z (kb/model-pipeline/mwmbuilder.md#lods-build-stages-and-subparts)."""
    return (-v[0], v[2], v[1])


def reversed_normals(mwm: Path) -> list[tuple[str, float]]:
    """Mesh parts of a built .mwm whose normals mostly face away from their triangles, with the share that does.
    The game's front faces are wound so that a normal points along -(v1 - v0) x (v2 - v0) (vanilla models, checked
    with mwm_info). MwmBuilder sometimes writes a part's normals reversed although the FBX has them right
    (kb/model-pipeline/mwmbuilder.md#building-one-model)."""
    import mwm_info  # noqa: E402
    info = mwm_info.parse(mwm.read_bytes(), geometry=True)
    verts, normals = info.get("vertices") or [], info.get("normals") or []
    if len(normals) != len(verts):
        return []
    out = []
    for part in info.get("parts", []):
        idx, against, total = part["indices"], 0, 0
        for t in range(0, len(idx) - 2, 3):
            a, b, c = (verts[i] for i in idx[t:t + 3])
            u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            w = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            g = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            if g == (0.0, 0.0, 0.0):
                continue
            for i in idx[t:t + 3]:
                n = normals[i]
                total += 1
                against += (n[0] * g[0] + n[1] * g[1] + n[2] * g[2]) > 0
        if total >= 30 and against > total / 2:
            out.append((part["material"]["name"] if part["material"] else "?", against / total))
    return out


def block_size(bounds: list[list[float]], grid: float) -> tuple[tuple[int, int, int], list[str]]:
    """Block size in cells (model axes) from the main model's Blender bounding box; warnings."""
    lo, hi = blender_to_model(bounds[0]), blender_to_model(bounds[1])
    ext = [abs(b - a) for a, b in zip(lo, hi)]
    centre = [(a + b) / 2 for a, b in zip(lo, hi)]
    # vanilla models overhang their cells a little (the industrial refinery by 4 cm on each side), so up to a tenth
    # of a cell beyond a whole number still counts as that number
    size = tuple(max(1, math.ceil(e / grid - 0.1)) for e in ext)
    warns = []
    if any(abs(c) > 0.02 * grid for c in centre):
        warns.append(f"the main model's bounding box is centred at {tuple(round(c, 3) for c in centre)} (model "
                     f"axes), not at the origin; Size and mountpoints assume the block's centre is the origin")
    return size, warns


def fmt_num(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def mountpoints(mps: list[dict], size: tuple[int, int, int], grid: float) -> tuple[list[dict], list[str], list[str]]:
    """Turn flat rectangles on the block's faces into <MountPoint> attributes. Returns (mountpoints, errors, warnings)."""
    out, errs, warns = [], [], []
    for mp in mps:
        if not mp["verts"]:
            errs.append(f"mountpoint {mp['name']}: mesh has no vertices")
            continue
        cells = [[m / grid + s / 2 for m, s in zip(blender_to_model(v), size)] for v in mp["verts"]]
        side = None
        for name, (origin, ex, ey, axis, at_max) in MP_SIDES.items():
            vals = [c[axis] for c in cells]
            plane = size[axis] if at_max else 0
            if max(vals) - min(vals) < 0.02 and abs(sum(vals) / len(vals) - plane) < 0.05:
                side = name
                break
        if side is None:
            errs.append(f"mountpoint {mp['name']}: not a flat shape on a face of the {size[0]}x{size[1]}x{size[2]} "
                        f"block (it must lie in the plane of one outer face, within {0.05 * grid:.3f} m)")
            continue
        origin, ex, ey, axis, _ = MP_SIDES[side]
        base = [o * s for o, s in zip(origin, size)]
        xs = [sum((c[i] - base[i]) * ex[i] for i in range(3)) for c in cells]
        ys = [sum((c[i] - base[i]) * ey[i] for i in range(3)) for c in cells]
        dim_x = sum(abs(e) * s for e, s in zip(ex, size))
        dim_y = sum(abs(e) * s for e, s in zip(ey, size))
        if min(xs) < -0.02 or min(ys) < -0.02 or max(xs) > dim_x + 0.02 or max(ys) > dim_y + 0.02:
            warns.append(f"mountpoint {mp['name']}: reaches past the edge of the {side} face; clamped")
        x0, x1 = max(0.0, min(xs)), min(dim_x, max(xs))
        y0, y1 = max(0.0, min(ys)), min(dim_y, max(ys))
        if x1 - x0 < 0.01 or y1 - y0 < 0.01:
            errs.append(f"mountpoint {mp['name']}: has no area on the {side} face")
            continue
        attrs = {"Side": side, "StartX": fmt_num(x0), "StartY": fmt_num(y0), "EndX": fmt_num(x1),
                 "EndY": fmt_num(y1)}
        for key, value in mp["props"].items():
            attr = MP_ATTRS.get(key.lower())
            if attr is None:
                continue
            attrs[attr] = str(value).lower() if isinstance(value, bool) else str(value)
        out.append({"name": mp["name"], "attrs": attrs})
    return out, errs, warns


def default_mountpoints(size: tuple[int, int, int]) -> list[dict]:
    """What a block without <MountPoints> gets: every face fully mountable (decompiled InitMountPoints)."""
    out = []
    for side, (_, ex, ey, _, _) in MP_SIDES.items():
        dx = sum(abs(e) * s for e, s in zip(ex, size))
        dy = sum(abs(e) * s for e, s in zip(ey, size))
        out.append({"Side": side, "StartX": "0", "StartY": "0", "EndX": str(dx), "EndY": str(dy)})
    return out


def stage_overrides(main: list[dict] | None, stage_sets: dict[int, list[dict]], stages: int,
                    size: tuple[int, int, int]) -> tuple[dict[int, list[dict]], list[str]]:
    """<MountPointOverrides> per build stage. stage_sets[n] is the whole set of mountpoint attributes the block should
    have at stage n. The game starts each stage from the previous stage's set (stage 1 from <MountPoints>) and
    replaces every side an override names (decompiled InitMountPoints, kb/sbc.md#mountpoints), so only the sides
    that differ are written; a side that must become empty gets one disabled zero-size mountpoint. Returns
    (overrides, errors)."""
    errs = [f"mountpoint collection for build stage {n}, but the model has "
            f"{stages} build stage{'s' if stages != 1 else ''}" for n in sorted(stage_sets) if n > stages]
    current = list(main) if main else default_mountpoints(size)
    out: dict[int, list[dict]] = {}
    canon = lambda mps: sorted(tuple(sorted(a.items())) for a in mps)  # noqa: E731
    for n in range(1, stages + 1):
        if n not in stage_sets:
            continue
        target = stage_sets[n]
        for side in MP_SIDES:
            have = [a for a in current if a["Side"] == side]
            want = [a for a in target if a["Side"] == side]
            if canon(have) == canon(want):
                continue
            out.setdefault(n, []).extend(want or [{"Side": side, "StartX": "0", "StartY": "0", "EndX": "0",
                                                   "EndY": "0", "Enabled": "false"}])
            current = [a for a in current if a["Side"] != side] + want
    return out, errs


def definition_snippet(size: tuple[int, int, int], mirror: dict, mps: list[dict], icon: str | None = None) -> str:
    lines = [f"<Icon>{icon}</Icon>"] if icon else []
    lines.append(f'<Size x="{size[0]}" y="{size[1]}" z="{size[2]}" />')
    for axis, (name, score) in mirror.items():
        lines.append(f"<Mirroring{axis}>{name}</Mirroring{axis}>  <!-- {score:.2f} of the surface matches -->")
    if mps:
        lines.append("<MountPoints>")
        for mp in mps:
            lines.append("    <MountPoint " + " ".join(f'{k}="{v}"' for k, v in mp["attrs"].items()) + " />")
        lines.append("</MountPoints>")
    return "\n".join(lines)


# Where vanilla CubeBlocks definitions put these elements (the order of LargeBlockSmallContainer and most others);
# a missing one is inserted after the nearest earlier one that exists.
SBC_ORDER = ["Id", "DisplayName", "Icon", "Description", "CubeSize", "BlockTopology", "Size", "ModelOffset", "Model",
             "Components", "CriticalComponent", "MountPoints", "BuildProgressModels", "BlockPairName", "MirroringX",
             "MirroringY", "MirroringZ"]
# Vanilla elements that describe the vanilla block or its model, not this one, and are dropped from the starter:
# armor-only elements (kb/procedures.md#add-a-block-with-a-custom-model), the vanilla size's pivot cells (default
# (Size-1)/2, kb/sbc.md#airtightness), the vanilla model's DLC, its mirrored twin, armor paint variants, the
# visibility flag of reskins, and the vanilla description.
SBC_DROP = ["Center", "MirroringCenter", "CubeDefinition", "Skeleton", "Variants", "DLC", "MirroringBlock",
            "GuiVisible", "Description"]
# Elements whose value names parts or positions of the vanilla model; kept, but reported for checking.
SBC_MODEL_HINT = re.compile(r"Model|Dummy|Subpart|ScreenAreas|Offset|Flare|Propeller", re.I)
SBC_SET = {"Model", "ModelOffset", "BuildProgressModels", "UseModelIntersection"}  # set here, or not a model part


def _set_child(defn: ET.Element, tag: str, new: ET.Element | None) -> None:
    """Replace defn's <tag> with new (None removes it), or insert new at its place in SBC_ORDER."""
    old = defn.find(tag)
    kids = list(defn)
    if old is not None:
        i = kids.index(old)
        defn.remove(old)
        if new is not None:
            defn.insert(i, new)
        return
    if new is None:
        return
    pos = len(kids)
    if tag in SBC_ORDER:
        for prev in reversed(SBC_ORDER[:SBC_ORDER.index(tag)]):
            found = defn.find(prev)
            if found is not None:
                pos = kids.index(found) + 1
                break
    defn.insert(pos, new)


def _el(tag: str, text: str | None = None, **attrs) -> ET.Element:
    e = ET.Element(tag, attrs)
    e.text = text
    return e


def find_vanilla_block(subtype: str) -> dict:
    """The vanilla CubeBlocks definition with this SubtypeId, and the definitions that hang off its ID: the
    EntityContainers entry of the same TypeId/SubtypeId and, for each of its default components without a SubtypeId
    of their own (or with the block's), the EntityComponents entry of that component type and the block's SubtypeId (the game looks them
    up that way: decompiled Sandbox.Game.dll, MyComponentContainerExtension.InitComponents). Returns {"block":
    element, "file": source path, "linked": [(list tag, element), ...]}."""
    block, containers, components = None, {}, {}
    for f in sbc_find.sbc_files([se_paths.require("content") / "Data"]):
        for list_tag, elem, (t, s) in sbc_find.iter_definitions(f):
            if s != subtype:
                continue
            key = sbc_find.norm_type(t)
            if list_tag == "CubeBlocks" and block is None:
                block = (elem, str(f), key)
            elif list_tag == "EntityContainers":
                containers[key] = elem
            elif list_tag == "EntityComponents":
                components[key] = elem
    if block is None:
        raise Fail(f"--like {subtype}: no vanilla block with that SubtypeId (find one: tools/sbc_find.py --type "
                   f"<TypeId> --list, or --subtype {subtype} --contains --list)")
    linked = []
    container = containers.get(block[2])
    if container is not None:
        linked.append(("EntityContainers", container))
        for comp in container.iter("Component"):
            if comp.get("SubtypeId") in (None, subtype):
                found = components.get(sbc_find.norm_type(comp.get("BuilderType", "")))
                if found is not None:
                    linked.append(("EntityComponents", found))
    return {"block": block[0], "file": block[1], "linked": linked}


def _rename(defn: ET.Element, name: str) -> None:
    id_el = defn.find("Id")
    if "Subtype" in id_el.attrib or "Type" in id_el.attrib:
        id_el.set("Subtype", name)
        return
    sub = id_el.find("SubtypeId")
    if sub is None:
        sub = ET.SubElement(id_el, "SubtypeId")
    sub.text = name


def starter_sbc(like: dict, name: str, model: str, size: tuple[int, int, int], grid: str,
                mirror: dict, mps: list[dict], icon: str | None, stages_xml: str | None) -> tuple[str, list[str]]:
    """A complete .sbc with one block definition: like["block"] (a vanilla definition of the same type) with the
    fields the model decides filled in, and copies of its linked definitions under the new SubtypeId. Returns (file
    text, notes for the user)."""
    base, source = like["block"], like["file"]
    defn = copy.deepcopy(base)
    notes = []
    base_id = sbc_find.def_id(base)
    _rename(defn, name)
    _set_child(defn, "DisplayName", _el("DisplayName", name))
    if icon:
        _set_child(defn, "Icon", _el("Icon", icon))
    else:
        notes.append("Icon: still the vanilla one (render one with --icon)")
    cube = "Large" if grid == "large" else "Small"
    if (defn.findtext("CubeSize") or "").strip() != cube:
        notes.append(f"CubeSize: {base_id[1]} is a {defn.findtext('CubeSize')} grid block; set to {cube}, so its "
                     f"components, PCU and stats are for the other grid size")
    _set_child(defn, "CubeSize", _el("CubeSize", cube))
    if (defn.findtext("BlockTopology") or "").strip() == "Cube":
        _set_child(defn, "BlockTopology", _el("BlockTopology", "TriangleMesh"))
    _set_child(defn, "Size", _el("Size", x=str(size[0]), y=str(size[1]), z=str(size[2])))
    _set_child(defn, "ModelOffset", _el("ModelOffset", x="0", y="0", z="0"))
    _set_child(defn, "Model", _el("Model", model))
    if mps:
        mp_el = _el("MountPoints")
        for mp in mps:
            mp_el.append(_el("MountPoint", **mp["attrs"]))
        _set_child(defn, "MountPoints", mp_el)
    elif defn.find("MountPoints") is not None:
        _set_child(defn, "MountPoints", None)
        notes.append("MountPoints: none in the .blend, so every face is mountable (vanilla's removed)")
    if stages_xml:
        _set_child(defn, "BuildProgressModels", ET.fromstring(stages_xml))
    elif defn.find("BuildProgressModels") is not None:
        _set_child(defn, "BuildProgressModels", None)
        notes.append("BuildProgressModels: no build stages in the .blend (vanilla's removed)")
    _set_child(defn, "BlockPairName", _el("BlockPairName", name))
    for axis in ("X", "Y", "Z"):
        value = mirror.get(axis, ("None", 1.0))[0]
        _set_child(defn, f"Mirroring{axis}", None if value == "None" else _el(f"Mirroring{axis}", value))
    dropped = [t for t in SBC_DROP if defn.find(t) is not None]
    for t in dropped:
        while defn.find(t) is not None:
            defn.remove(defn.find(t))
    if dropped:
        notes.append("removed (they belong to the vanilla block or its model): " + ", ".join(dropped))
    hints = sorted({c.tag for c in defn if SBC_MODEL_HINT.search(c.tag) and c.tag not in SBC_SET})
    if hints:
        notes.append("kept from vanilla, but they refer to the vanilla model's parts or positions; check them "
                     "against yours: " + ", ".join(hints))
    if (defn.findtext("IsAirTight") or "").strip().lower() == "true":
        notes.append("IsAirTight: true (from vanilla) seals every face of the block; without it, a face is sealed "
                     "where a mountpoint covers it (kb/sbc.md#airtightness)")
    notes.append("BlockPairName: set to the SubtypeId; give the large and small grid versions the same one")
    notes.append("still vanilla's, to adjust: Components, CriticalComponent, BuildTimeSeconds, PCU and the "
                 "type's own values")
    defn.insert(0, ET.Comment(f" Starter written by tools/mwm_build.py from vanilla {base_id[0]}/{base_id[1]} "
                              f"({Path(source).name}). Still vanilla's: components, build time, PCU, stats. "))
    out = [("CubeBlocks", defn)]
    for list_tag, elem in like["linked"]:
        e = copy.deepcopy(elem)
        _rename(e, name)
        for comp in e.iter("Component"):
            if comp.get("SubtypeId") == base_id[1]:
                comp.set("SubtypeId", name)
        out.append((list_tag, e))
        hints = sorted({c.tag for c in e if SBC_MODEL_HINT.search(c.tag) or c.tag.endswith("Name")})
        t = sbc_find.def_id(elem)[0]
        extra = ""
        sz = e.find("Size")
        if sz is not None and sbc_find.norm_type(t) == "inventory":
            dims = [float(sz.get(k, "0")) for k in "xyz"]
            litres = fmt_num(dims[0] * dims[1] * dims[2] * 1000)
            extra = f"; its Size {' x '.join(fmt_num(d) for d in dims)} m (= {litres} L) is vanilla's inventory space"
        if hints:
            extra += "; check " + ", ".join(hints) + " against your model"
        notes.append(f"copied the linked {list_tag} entry {t}/{base_id[1]} as {t}/{name}{extra}")
    return sbc_find.wrap(out), notes


def _rot(axis: int, quarter: int) -> tuple:
    """VRageMath Matrix.CreateRotationX/Y/Z for quarter * 90 degrees (row-vector convention), as an integer 3x3."""
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][quarter % 4]
    if axis == 0:
        return ((1, 0, 0), (0, c, s), (0, -s, c))
    if axis == 1:
        return ((c, 0, -s), (0, 1, 0), (s, 0, c))
    return ((c, s, 0), (-s, c, 0), (0, 0, 1))


def _mul(a: tuple, b: tuple) -> tuple:
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


# The rotation the game gives a mirrored copy for each MySymmetryAxisEnum value, in the block's own axes
# (decompiled Sandbox.Game.dll, MyCubeBuilderGizmo.MirrorGizmoSpace; "A then B" is
# CreateRotationB * CreateRotationA * blockMatrix). Half = -90 degrees, MinusHalf = +90; the first value of each
# compound is a 180 degree turn. The Offset* values also move the copy and are not offered.
_X, _Y, _Z = 0, 1, 2
_ID = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
MIRROR_ENUMS: dict[str, tuple] = {"None": _ID, "X": _rot(_X, 2), "Y": _rot(_Y, 2), "Z": _rot(_Z, 2),
                                  "HalfX": _rot(_X, -1), "HalfY": _rot(_Y, -1), "HalfZ": _rot(_Z, -1),
                                  "MinusHalfX": _rot(_X, 1), "MinusHalfY": _rot(_Y, 1), "MinusHalfZ": _rot(_Z, 1)}
for _first in "XYZ":
    for _name, _then in (("HalfY", _rot(_Y, 1)), ("HalfX", _rot(_X, -1)), ("HalfZ", _rot(_Z, -1)),
                         ("MinusHalfZ", _rot(_Z, 1)), ("MinusHalfX", _rot(_X, 1))):
        MIRROR_ENUMS[_first + _name] = _mul(_then, _rot("XYZ".index(_first), 2))


MIRROR_GOOD = 0.9  # below this share of matching surface cells, no rotation is a convincing mirror image
MIRROR_MIN_CELLS = 20  # materials covering fewer cells are too small to judge


def surface_cells(tris: list, cell: float) -> set:
    """(material, i, j, k) of every cell of size `cell` the model's surface passes through; tris in model space."""
    out = set()
    step = cell / 2
    for mat, a, b, c in tris:
        edges = [math.dist(a, b), math.dist(b, c), math.dist(c, a)]
        n = max(1, math.ceil(max(edges) / step))
        for i in range(n + 1):
            for j in range(n + 1 - i):
                u, v = i / n, j / n
                w = 1 - u - v
                out.add((mat,) + tuple(round((u * a[k] + v * b[k] + w * c[k]) / cell) for k in range(3)))
    return out


def mirroring(tris: list, cells: int = 40) -> dict[str, list[tuple[str, float, float, str | None]]]:
    """For each block axis (MirroringX/Y/Z): the MySymmetryAxisEnum values ranked by how well the rotated block
    matches its mirror image across that axis: (name, score, worst material's score, that material). The score is
    the intersection over union of the surface cells, materials kept apart; the worst material's score catches a
    small detail (a screen, a marking) that ends up on the wrong side. tris: (material, v0, v1, v2), model space."""
    ext = max(abs(v[k]) for t in tris for v in t[1:] for k in range(3)) or 1.0
    s = surface_cells(tris, 2 * ext / cells)
    uniq: dict[tuple, str] = {}
    for name, m in MIRROR_ENUMS.items():
        uniq.setdefault(m, name)  # several values give the same rotation; keep the first (simplest) name
    result = {}
    for axis in range(3):
        mirrored = {(c[0],) + tuple(-c[k + 1] if k == axis else c[k + 1] for k in range(3)) for c in s}
        scores = []
        for m, name in uniq.items():
            rotated = {(c[0],) + tuple(sum(c[1 + i] * m[i][j] for i in range(3)) for j in range(3)) for c in s}
            inter, union = rotated & mirrored, rotated | mirrored
            worst, worst_mat = 1.0, None
            for mat in {c[0] for c in s}:
                u = sum(1 for c in union if c[0] == mat)
                if u >= MIRROR_MIN_CELLS:
                    share = sum(1 for c in inter if c[0] == mat) / u
                    if share < worst:
                        worst, worst_mat = share, mat
            scores.append((name, len(inter) / len(union), worst, worst_mat))
        # Best overall first; between near-equal ones the one that keeps every material in place; stable sort, so a
        # full tie keeps the simpler name.
        scores.sort(key=lambda x: (-round(x[1], 2), -round(x[2], 2)))
        result["XYZ"[axis]] = scores
    return result


ICON_VIEW = (1.0, -1.0, 0.5)  # from the model towards the camera, Blender axes: front-left, about 20 degrees up
ICON_TEXTURE_MAX = 1024  # px; enough for a 128 px icon
ICON_SLOTS = {"ColorMetalTexture": "cm", "NormalGlossTexture": "ng", "AddMapsTexture": "add",
              "AlphamaskTexture": "alpha"}


def material_library(mats: Path) -> dict[str, dict[str, str]]:
    """Material name -> its parameters, from the Mod SDK's material XML files."""
    lib: dict[str, dict[str, str]] = {}
    for xml in mats.glob("*.xml"):
        try:
            root = ET.parse(xml).getroot()
        except ET.ParseError:
            continue
        for m in root.iter("Material"):
            lib.setdefault(m.get("Name", ""), {p.get("Name", ""): (p.text or "").strip() for p in m.iter("Parameter")})
    return lib


def texconv_exe() -> Path:
    tools = se_paths.find().get("game_tools")
    exe = tools / "TexturePacking/Tools/texconv.exe" if tools else None
    if exe is None or not exe.is_file():
        raise Fail("texconv.exe not found in the game's Tools folder (kb/model-pipeline/textures-audio.md)")
    return exe


def icon_textures(materials: list[str], mats: Path, work: Path, env: dict) -> dict[str, dict[str, str]]:
    """PNG copies of the game textures of the vanilla materials, for Blender (which cannot read BC7). Converted
    once with texconv into tools/.cache/icon-textures/."""
    import mwm_info  # noqa: E402 (resolves game paths case-insensitively)
    lib = material_library(mats)
    content = se_paths.find().get("content")
    out: dict[str, dict[str, str]] = {}
    for name in materials:
        params = lib.get(name)
        if not params or content is None:
            continue
        for param, slot in ICON_SLOTS.items():
            rel = params.get(param)
            src = mwm_info.find_ci(content, rel) if rel else None
            if src is None:
                continue
            dest_dir = CACHE / "icon-textures" / Path(rel.replace("\\", "/")).parent
            png = dest_dir / (src.stem + ".png")
            if not png.is_file():
                dest_dir.mkdir(parents=True, exist_ok=True)
                h, w = struct.unpack_from("<II", src.read_bytes()[:20], 12)  # DDS header: height, width
                scale = min(1.0, ICON_TEXTURE_MAX / max(w, h, 1))  # game textures are up to 4096 px
                run(["wine", str(texconv_exe()), "-ft", "PNG", "-w", str(max(1, int(w * scale))), "-h",
                     str(max(1, int(h * scale))), "-y", "-o", winpath(dest_dir), winpath(src)], work,
                    work / f"texconv_icon_{src.stem}.log", env)
                upper = dest_dir / (src.stem + ".PNG")  # texconv writes an upper-case extension
                if upper.is_file():
                    upper.replace(png)
            if png.is_file():
                out.setdefault(name, {})[slot] = str(png)
    return out


def render_icon(blend: Path, icon: Path, objects: list[str], materials: list[str], size: int, work: Path,
                env: dict) -> None:
    """Render the block icon with Blender (Cycles, CPU) and write it as .png, or as a BC7 .dds with mips."""
    print("icon: game textures for " + (", ".join(materials) or "-"))
    textures = icon_textures(materials, materials_dir(), work, env)
    png = work / "icon.png"
    script = work / "icon.py"
    script.write_text(ICON_SCRIPT)
    args = json.dumps({"objects": objects, "textures": textures, "png": str(png), "size": size,
                       "view": ICON_VIEW, "lens": 50, "fill": 0.75, "samples": 32, "paint": 0.5,
                       "light": 1.4, "supersample": 4})
    print("icon: Blender render")
    run([blender_exe(), "-b", "--factory-startup", str(blend), "--python", str(script), "--", args], work,
        work / "icon.log")
    if not png.is_file():
        raise Fail(f"Blender rendered no icon; output in {work / 'icon.log'}")
    icon.parent.mkdir(parents=True, exist_ok=True)
    if icon.suffix.lower() == ".png":
        shutil.copyfile(png, icon)
        return
    # The format vanilla icons use: BC7_UNORM_SRGB with all mips (verified on the game's icons).
    run(["wine", str(texconv_exe()), "-nogpu", "-ft", "DDS", "-f", "BC7_UNORM_SRGB", "-sepalpha", "-sRGB", "-y",
         "-o", winpath(work), winpath(png)], work, work / "texconv_icon.log", env)
    dds = next((p for p in (work / "icon.DDS", work / "icon.dds") if p.is_file()), None)
    if dds is None:
        raise Fail(f"texconv wrote no icon .dds; output in {work / 'texconv_icon.log'}")
    shutil.copyfile(dds, icon)


def icon_rel(icon: Path) -> str | None:
    """The <Icon> path: from the icon's last Textures/ folder on, with backslashes."""
    parts = icon.resolve().parts
    idx = [i for i, p in enumerate(parts) if p.lower() == "textures"]
    return "\\".join(parts[idx[-1]:]) if idx else None


def build(blend: Path, name: str, out: Path, work: Path, subpart: bool, textures_out: Path | None,
          grid: str = "large", icon: Path | None = None, icon_only: bool = False, icon_size: int = 128,
          sbc: Path | None = None, like: dict | None = None) -> list[Path]:
    prefix = wine_prefix()
    mats = materials_dir()
    env = dict(os.environ, WINEPREFIX=str(prefix), WINEDEBUG="-all")

    # MwmBuilder needs a Models\ folder in the source path, writes each .mwm next to its FBX, and stores a LOD as
    # the source folder from Models\ on plus <Name>_LOD<n> (decompiled MyModelBuilder.Build). So the work folder
    # mirrors --out from its Models/ part on, and LOD references come out as the game will look them up.
    rel = models_rel(out) or ["Models"]
    src = work.joinpath(*rel)
    hk = work / "collision"  # kept apart so MwmBuilder never sees the collision FBX
    for d in (src, hk, work / "out"):
        d.mkdir(parents=True, exist_ok=True)

    print("1/4 Blender export")
    script = work / "export.py"
    script.write_text(BLENDER_SCRIPT)
    report_path = work / "export.json"
    args = json.dumps({"src": str(src), "hk": str(hk), "name": name, "subpart": subpart,
                       "report": str(report_path)})
    run([blender_exe(), "-b", "--factory-startup", str(blend), "--python", str(script), "--", args],
        work, work / "blender.log")
    if not report_path.is_file():
        raise Fail(f"Blender wrote no report; output in {work / 'blender.log'}")
    rep = json.loads(report_path.read_text())
    models = rep["models"]
    for m in models:
        print(f"  {m['name']} ({m['collection']}): visual {', '.join(m['visual']) or '-'}; "
              f"collision {', '.join(m['collision']) or '-'}; empties {', '.join(m['empties']) or '-'}")
    for w in rep["warnings"]:
        print(f"  warning: {w}")
    if rep["placeholders"]:
        print(f"  placeholder diffuse image added for: {', '.join(rep['placeholders'])}")
    used = {mat for m in models for mat in m["materials"]}
    custom: dict = {}
    if not rep["errors"] and not icon_only:  # the icon renders custom materials as set up in the .blend
        custom, errs = custom_materials(rep["material_info"], used, known_materials(mats), mats, textures_out,
                                        work, env)
        rep["errors"] += errs
        for n, params in custom.items():
            print(f"  custom material {n}: " + ", ".join(f"{k}={v}" for k, v in params.items()))
    mp_list, size, mirror, stage_mps, mp_overrides = [], None, {}, {}, {}
    if subpart and rep.get("mountpoints"):
        rep["errors"].append("mountpoints belong to the block's main model, not a subpart")
    elif not subpart and rep.get("main_bounds"):
        size, w = block_size(rep["main_bounds"], GRID[grid])
        if rep.get("mountpoints") or rep.get("mountpoint_stages"):
            by_stage: dict[int, list[dict]] = {n: [] for n in rep.get("mountpoint_stages", [])}
            for mp in rep["mountpoints"]:
                by_stage.setdefault(mp.get("stage", 0), []).append(mp)
            for n, mps in sorted(by_stage.items()):
                done, e, w2 = mountpoints(mps, size, GRID[grid])
                rep["errors"] += e
                w += w2
                if n == 0:
                    mp_list = done
                else:
                    stage_mps[n] = [d["attrs"] for d in done]
            stages_n = sum(1 for m in models if m["bs"] and not m["lod"])
            mp_overrides, e = stage_overrides([d["attrs"] for d in mp_list] if 0 in by_stage else None,
                                              stage_mps, stages_n, size)
            rep["errors"] += e
        if rep.get("main_tris"):
            tris = [(t[0],) + tuple(blender_to_model(v) for v in t[1:]) for t in rep["main_tris"]]
            for axis, ranked in mirroring(tris).items():
                best, score, worst, worst_mat = ranked[0]
                mirror[axis] = (best, score)
                if score < MIRROR_GOOD or worst < MIRROR_GOOD:
                    detail = (f"{score:.2f} of the surface matches" if score < MIRROR_GOOD else
                              f"material {worst_mat} matches only {worst:.2f}")
                    w.append(f"Mirroring{axis}: no rotation makes the block look like its mirror image across "
                             f"{axis} (best {best}: {detail}); an exact mirror needs a mirrored copy of the block, "
                             f"named in <MirroringBlock>")
        for x in w:
            print(f"  warning: {x}")
    if any(m["lods"] for m in models) and models_rel(out) is None:
        rep["errors"].append(f"{out} is not under a Models/ folder; LOD references would not resolve in game")
    if rep["errors"]:
        raise Fail("; ".join(rep["errors"]))
    main = next((m for m in models if m["bs"] == 0 and m["lod"] == 0), None)
    if icon_only:
        render_icon(blend, icon, main["visual"], main["materials"], icon_size, work, env)
        if size:
            print("for the block definition:\n" + definition_snippet(size, mirror, mp_list, icon_rel(icon)))
        return [icon]
    for m in models:
        if not (src / f"{m['name']}.fbx").is_file():
            raise Fail(f"no FBX written for {m['name']}; output in {work / 'blender.log'}")

    with_collision = [m for m in models if m["collision"]]
    if with_collision:
        for m in with_collision:
            n = m["name"]
            hkt_fbx, hkt = hk / f"{n}.hkt.fbx", hk / f"{n}.hkt"
            print(f"2/4 FBXImporter: {n}")
            run(["wine", str(CACHE / "FBXImporter.exe"), winpath(hkt_fbx), winpath(hkt)], hk,
                work / f"fbximporter_{n}.log", env)
            if not hkt.is_file():
                raise Fail(f"FBXImporter wrote no .hkt; output in {work / f'fbximporter_{n}.log'}")
            print(f"3/4 Havok filter manager: {n}")
            out_text = run(["wine", str(prefix / HAVOK_FILTER), "-t", "-s", winpath(CACHE / "default.hko"),
                            "-p", winpath(hkt), winpath(hkt)], hk, work / f"filter_{n}.log", env, ok_codes=(0, 1))
            found = re.search(r"Created (\d+) rigid bod\w*", out_text)
            if not found or found.group(1) == "0":
                raise Fail(f"Havok created no rigid bodies; output in {work / f'filter_{n}.log'}")
            print(f"  {found.group(0)}")
            shutil.copyfile(hkt, src / f"{n}.hkt")  # MwmBuilder embeds <Name>.hkt from next to the FBX
        main_hkt = src / f"{name}.hkt"
        for m in models:
            # A build stage without its own collision gets the main model's, as SEUT does (export_mwm).
            if m["bs"] and not m["lod"] and not m["collision"] and main_hkt.is_file():
                shutil.copyfile(main_hkt, src / f"{m['name']}.hkt")
                print(f"  {m['name']}: no collision objects, uses {name}'s collision")
    else:
        print("2/4, 3/4 skipped: no collision objects (the model will have no collision)")

    print("4/4 MwmBuilder")
    for m in models:
        lods = [(d, "\\".join(rel + [f"{m['name']}_LOD{i}"])) for i, d in enumerate(m["lods"], 1)]
        write_xml(src / f"{m['name']}.xml", m["name"], m["materials"], lods, custom)
    out_text = run(["wine", str(MWMBUILDER_DIR / "MwmBuilder.exe"), "/f", f"/s:{winpath(src)}", f"/m:{name}*.fbx",
                    f"/o:{winpath(work / 'out')}", f"/x:{winpath(mats)}"], src, work / "mwmbuilder.log", env)
    # MwmBuilder puts a warning's text on the line after "WARNING:"; repeated messages are counted, not repeated
    lines = out_text.splitlines()
    seen: dict[str, int] = {}
    for i, line in enumerate(lines):
        if re.search(r"not found|error|exception|warning", line, re.I) and "MESA-EGL" not in line:
            text = line.strip()
            if text.endswith("WARNING:") and i + 1 < len(lines):
                text = lines[i + 1].strip()
            key = re.sub(r"\(indices [^)]*\)", "", text)
            if key not in seen:
                print(f"  mwmbuilder: {text}")
            seen[key] = seen.get(key, 0) + 1
    for key, n in seen.items():
        if n > 1:
            print(f"  mwmbuilder: ({n} times) {key}")
    built = []
    for m in models:
        mwm = src / f"{m['name']}.mwm"
        if not mwm.is_file():
            raise Fail(f"MwmBuilder wrote no {mwm.name}; output in {work / 'mwmbuilder.log'}")
        built.append(mwm)
        for mat, share in reversed_normals(mwm):
            print(f"  warning: {mwm.name}: {share:.0%} of the normals of material {mat} face away from their "
                  f"triangles; it will be lit from the wrong side (kb/model-pipeline/mwmbuilder.md#building-one-model)")
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for mwm in built:
        shutil.copyfile(mwm, out / mwm.name)
        written.append(out / mwm.name)
    stages = sum(1 for m in models if m["bs"] and not m["lod"])
    stages_xml = build_progress_snippet(rel, name, stages, mp_overrides) if stages else None
    if stages_xml:
        print("build stages for the block definition:\n" + stages_xml)
    if icon:
        render_icon(blend, icon, main["visual"], main["materials"], icon_size, work, env)
        written.append(icon)
    if size:
        print("for the block definition:\n" + definition_snippet(size, mirror, mp_list, icon_rel(icon) if icon else None))
    if sbc and size:
        text, notes = starter_sbc(like, name, "\\".join(rel + [f"{name}.mwm"]), size, grid, mirror,
                                  mp_list, icon_rel(icon) if icon else None, stages_xml)
        if sbc.exists():
            print(f"starter .sbc: {sbc} exists, not overwritten (paste the snippets above into it, or delete it "
                  f"to get a new starter)")
        else:
            sbc.parent.mkdir(parents=True, exist_ok=True)
            sbc.write_text(text, encoding="utf-8")
            written.append(sbc)
            print(f"starter .sbc from vanilla {'/'.join(sbc_find.def_id(like['block']))}:")
            for n in notes:
                print(f"  {n}")
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("blend", nargs="?", type=Path, help="the .blend to build")
    ap.add_argument("--out", type=Path, help="folder for the .mwm (inside the mod's Models/)")
    ap.add_argument("--name", help="model name, i.e. the .mwm file name (default: the .blend's name)")
    ap.add_argument("--subpart", action="store_true",
                    help="the .blend is a subpart model (exported with forward -Z, as SEUT does for subparts)")
    ap.add_argument("--textures", type=Path,
                    help="folder (inside the mod's Textures/) for .dds files converted from a custom material's images")
    ap.add_argument("--grid", choices=GRID, default="large",
                    help="grid size of the block, for its Size and mountpoints (default: large, 2.5 m cells)")
    ap.add_argument("--icon", type=Path,
                    help="also render the block icon to this .png or .dds (inside the mod's Textures/)")
    ap.add_argument("--icon-only", action="store_true", help="render only the icon (no .mwm; --out not needed)")
    ap.add_argument("--icon-size", type=int, default=128, help="icon size in pixels (default 128, as vanilla)")
    ap.add_argument("--sbc", type=Path,
                    help="also write a starter block definition to this .sbc (inside the mod's Data/), copied from "
                         "the vanilla block --like with the model's fields filled in; an existing file is kept")
    ap.add_argument("--like", metavar="SUBTYPE",
                    help="SubtypeId of the vanilla block to copy for --sbc (same block type as yours)")
    ap.add_argument("--keep", action="store_true", help="keep the work folder with the FBX, XML, .hkt and logs")
    ap.add_argument("--check", action="store_true", help="only report which prerequisites are present")
    a = ap.parse_args()

    rows = check_setup()
    if a.check:
        for what, ok, detail in rows:
            print(f"{'ok ' if ok else 'MISSING'}  {what}: {detail}")
        return 0 if all(ok for what, ok, _ in rows if not what.startswith("cache:")) else 2
    if a.icon_only and not a.icon:
        ap.error("--icon-only needs --icon")
    if a.icon and a.icon.suffix.lower() not in (".png", ".dds"):
        ap.error("--icon: give a .png or .dds file")
    if bool(a.sbc) != bool(a.like):
        ap.error("--sbc and --like go together")
    if a.sbc and (a.subpart or a.icon_only):
        ap.error("--sbc is for a block's main model (not with --subpart or --icon-only)")
    if a.icon_only and not a.out:
        a.out = Path(tempfile.gettempdir()) / "Models"  # not written; only names the work folder's layout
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
    if a.textures and textures_rel(a.textures) is None:
        ap.error(f"--textures {a.textures}: must be inside a Textures/ folder (models store paths from there on)")
    if a.icon and icon_rel(a.icon) is None:
        print(f"warning: --icon {a.icon} is not under a Textures/ folder", file=sys.stderr)
    if a.sbc and "data" not in (p.lower() for p in a.sbc.resolve().parts[:-1]):
        print(f"warning: --sbc {a.sbc} is not under a Data/ folder; the game reads definitions only from there",
              file=sys.stderr)
    like = None
    if a.like:
        try:
            like = find_vanilla_block(a.like)
        except Fail as e:
            print(e, file=sys.stderr)
            return 2
    if models_rel(a.out) is None and not a.icon_only:
        print(f"warning: {a.out} is not under a Models/ folder; the game expects .mwm files there", file=sys.stderr)

    try:
        fetch()
    except (OSError, Fail) as e:
        print(f"download failed: {e}", file=sys.stderr)
        return 2
    work = Path(tempfile.mkdtemp(prefix=f"mwm_build_{name}_"))
    try:
        written = build(a.blend.resolve(), name, a.out, work, a.subpart, a.textures, a.grid,
                        a.icon, a.icon_only, a.icon_size, a.sbc, like)
    except Fail as e:
        print(f"FAILED: {e}\nwork folder kept: {work}", file=sys.stderr)
        return 1
    for dest in written:
        print(f"wrote {dest}")
    if a.keep:
        print(f"work folder: {work}")
    else:
        shutil.rmtree(work)
    return 0


if __name__ == "__main__":
    sys.exit(main())
