# Collision under Wine

SEUT makes the `.hkt` in three steps (SEUT source: `export/seut_ot_export.py`, `export/havok/seut_havok_hkt.py`).
All three run under Wine without SEUT (verified here: Wine 11.22, Havok Content Tools 2013.1, a 2.5 m box):

1. **Collision FBX** `<Name>.hkt.fbx`: the collision objects (at most 10, no unapplied modifiers, no `COMPOUND`
   shape). A block with more solid parts than that can join a part with what it stands against into one convex
   hull (a wall and the cabinets along it): the hull also fills the space between them, so pick neighbours whose
   gap nobody walks into (built here: Havok made 10 bodies from 10 such objects; how they feel in game not verified). SEUT's custom FBX exporter writes six properties on each Blender rigid body: `hkTypeRigidBody` =
   `hkRigidBody`, `mass`, `friction`, `restitution`, `hkTypeShape` = `hkShape`, `shapeType` (`Box`, `Sphere`,
   `Cylinder`, `Capsule`, `Hull`, `Mesh`), and `extraRadius` when the collision margin is on
   (`export/seut_custom_fbx_exporter.py`). **Blender's stock exporter does the same** when the object has these as
   custom properties and `use_custom_props=True` is passed. Without them the filter reports
   `No rigid bodies created`; with them, `Created 1 rigid bodies`. Without `extraRadius` it warns that the
   calculated extra radius is 0.
   **Transforms**: the game keeps only the *shapes* of a `.hkt` and drops each rigid body's transform:
   `MyModel` loads it with `HkShapeLoader.LoadShapesListFromBuffer` into a `List<HkShape>` (decompiled
   `VRage.Game.dll`). So a collision object's position and rotation must end up inside its shape. SEUT exports
   the collision FBX with `bake_space_transform=True` and the visual FBX without
   (`export/seut_export_utils.py`, `export_to_fbxfile`). With Blender's stock exporter (5.2) that alone breaks
   anything off-centre: it bakes only the axis swap into the vertices and keeps the object's offset in the
   node transform, which the game ignores. Two off-centre boxes then show up crossed at the block centre
   (verified here in game with F11 physics primitives, and in the `.hkt` written as XML by setting
   `xmlFormat` to `true` in the `.hko`). Baking each collision object's world transform into its mesh and
   leaving the object at the origin fixes it: the filter wraps each offset box in an `hkpConvexTranslateShape`
   or `hkpConvexTransformShape` in SE axes (verified here: in the XML `.hkt`, and in game on an off-centre
   L-shape with F11 physics primitives and by walking on it; `tools/mwm_build.py` does this). Baking world
   transforms also covers rotated and parented collision objects: a rotated Box collider stays an oriented box
   (an `hkpBoxShape` with the true half-extents in an `hkpConvexTransformShape` carrying the rotation), not an
   axis-aligned box around it (verified here: a box turned 45° about up, a box tilted 30° parented to a turned
   convex hull with unapplied scale; right in the XML `.hkt` and in game with F11 physics primitives).
   FBXImporter's raw output is already an XML tagfile.
2. **FBXImporter**: `FBXImporter.exe <Name>.hkt.fbx <Name>.hkt`, shipped in SEUT's `tools/` folder (in its git
   repository). It needs no extra runtime, has Havok 2013.1 built in, and prints harmless `MESA-EGL` and
   `Flushing denormals` warnings. The output lands in the output path's folder.
3. **Filter manager**: `hctStandAloneFilterManager.exe -t -s <options>.hko -p <Name>.hkt <Name>.hkt` with SEUT's
   `export/havok/default.hko` (rigid bodies, prune types, write tagfile). SEUT accepts exit codes 0 and 1.
