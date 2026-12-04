#!/usr/bin/env python3
"""Lint a Space Engineers mod's content before it goes into the game.

Catches the mistakes the game fails on silently or with vague errors (rules from kb/sbc.md, kb/mod-structure.md,
kb/assets.md, kb/publishing.md):

  errors    .sbc extension not lower-case · XML not well-formed · a list element opened twice in one file ·
            .mwm outside a Models/ folder or not readable · no Data/ folder · thumbnail of 1 MB or more (Steam limit) ·
            mdk.ini whose ignores= does not keep mdk.ini and mdk.local.ini out of the deployed mod
  warnings  duplicate definition IDs inside the mod · asset paths found in neither the mod nor the game ·
            new SubtypeIds without the mod's prefix (from MOD.md) · {LOC:key} with no key in MyTexts*.resx ·
            no thumbnail, or smaller than 512x288 (mod.io) · source files that would be published ·
            Data/Scripts inside an MDK2 project · modinfo.sbmi only in the deployed folder or out of sync ·
            textures, LOD models and geometry files a .mwm references that are in neither the mod nor the game ·
            XSD schema errors (--schema)

Targets: with no arguments, every MDK2 mod project in the repo (a folder with a .csproj and an mdk.ini saying
type=mod). A path may also be an MDK2 project, a plain mod folder (one with Data/), or, with --loose, any folder of
.sbc files (file-level checks only; used for templates/).

Usage:
    python3 tools/check_mod.py                       # all mod projects in the repo
    python3 tools/check_mod.py MyMod                 # one project
    python3 tools/check_mod.py --loose templates/sbc
    python3 tools/check_mod.py --schema              # also validate against the unofficial XSD (needs xmllint)

Exit code 0 = no errors (warnings allowed unless --strict), 1 = errors, 2 = bad usage. Read-only, except that
--schema downloads the XSD once into tools/.cache/. Standard library only.
"""

from __future__ import annotations

import argparse
import configparser
import re
import shutil
import struct
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import se_paths  # noqa: E402
import mwm_info  # noqa: E402
from sbc_find import def_id, definitions_of, norm_type, sbc_files  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SCHEMA_URL = "https://storage.googleapis.com/unofficial-keen-schemas/latest/space-vanilla.xsd"
# Schema messages that vanilla files trigger too (kb/tools.md): block <Components> entries are written
# <Component Subtype="…" Count="…"/> by the game, which the published schema does not allow.
SCHEMA_FALSE_POSITIVES = (
    "Element 'Component', attribute 'Subtype': The attribute 'Subtype' is not allowed.",
    "Element 'Component', attribute 'Count': The attribute 'Count' is not allowed.",
)
SCHEMA_CACHE = REPO / "tools/.cache/space-vanilla.xsd"
ASSET_EXT = (".mwm", ".dds", ".png", ".jpg", ".wav", ".xwm")
SOURCE_EXT = {".blend", ".blend1", ".fbx", ".hkt", ".psd", ".xcf", ".kra", ".csproj", ".sln", ".cs.bak"}
STEAM_THUMB_MAX = 1024 * 1024
MODIO_THUMB_MIN = (512, 288)


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: Path | str, msg: str) -> None:
        self.errors.append(f"ERROR {rel(where)}: {msg}")

    def warn(self, where: Path | str, msg: str) -> None:
        self.warnings.append(f"WARN  {rel(where)}: {msg}")


def rel(path: Path | str) -> str:
    path = Path(path)
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


# --- targets -------------------------------------------------------------------------------------------------------

class Target:
    """A thing to check. content = the folder that becomes the mod root; project = the MDK2 project folder or None."""

    def __init__(self, content: Path, project: Path | None, loose: bool = False) -> None:
        self.content = content
        self.project = project
        self.loose = loose

    @property
    def name(self) -> str:
        return (self.project or self.content).name


def mdk_type(project: Path) -> str | None:
    ini = project / "mdk.ini"
    if not ini.is_file():
        return None
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",), strict=False)
    try:
        cp.read(ini, encoding="utf-8")
        return cp.get("mdk", "type", fallback=None)
    except configparser.Error:
        return None


def mdk_ignores(project: Path) -> list[str]:
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",), strict=False)
    try:
        cp.read(project / "mdk.ini", encoding="utf-8")
        return [g.strip() for g in cp.get("mdk", "ignores", fallback="").split(",") if g.strip()]
    except configparser.Error:
        return []


def is_mod_project(path: Path) -> bool:
    return path.is_dir() and any(path.glob("*.csproj")) and mdk_type(path) == "mod"


def find_targets(paths: list[Path], loose: bool) -> list[Target]:
    if not paths:
        projects = sorted({p.parent for p in REPO.glob("*/*.csproj") if is_mod_project(p.parent)})
        return [Target(p / "Content", p) for p in projects]
    targets = []
    for p in paths:
        p = p.resolve()
        if loose:
            targets.append(Target(p, None, loose=True))
        elif is_mod_project(p):
            targets.append(Target(p / "Content", p))
        elif (p / "Data").is_dir() or p.name.lower() == "content":
            targets.append(Target(p, None))
        else:
            sys.exit(f"check_mod: {rel(p)} is not an MDK2 mod project or a mod folder (use --loose for loose .sbc)")
    return targets


# --- file-level checks ---------------------------------------------------------------------------------------------

def check_sbc_file(path: Path, report: Report) -> ET.Element | None:
    if path.suffix != ".sbc":
        report.error(path, f"extension '{path.suffix}' must be lower-case '.sbc' or the game ignores the file")
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        report.error(path, f"not well-formed XML: {e}")
        return None
    if root.tag != "Definitions":
        report.warn(path, f"root element is <{root.tag}>, expected <Definitions>")
        return root
    for tag, n in Counter(child.tag for child in root).items():
        if n > 1:
            report.error(path, f"<{tag}> is opened {n} times; each later one replaces the earlier ones")
    return root


# --- mod-level checks ----------------------------------------------------------------------------------------------

def definition_key(list_tag: str, elem: ET.Element) -> tuple[str, str, str] | None:
    """Identity used for duplicate detection. Block categories are keyed by <Name>, not by Id."""
    ident = def_id(elem)
    if ident is None:
        return None
    if list_tag == "CategoryClasses":
        return (list_tag, "category", (elem.findtext("Name") or "").strip())
    return (list_tag, norm_type(ident[0]), ident[1])


def mod_prefix() -> str | None:
    mod_md = REPO / "MOD.md"
    if not mod_md.is_file():
        return None
    m = re.search(r"SubtypeId prefix\s*\|\s*`([^`]+)`", mod_md.read_text(encoding="utf-8"))
    if not m or "<" in m.group(1):
        return None
    return m.group(1)


_vanilla_ids: set[tuple[str, str]] | None = None


def vanilla_ids(game_content: Path | None) -> set[tuple[str, str]]:
    global _vanilla_ids
    if _vanilla_ids is None:
        _vanilla_ids = set()
        if game_content is not None:
            for f in sbc_files([game_content / "Data"]):
                try:
                    root = ET.parse(f).getroot()
                except ET.ParseError:
                    continue
                for _, _, ident in definitions_of(root):
                    _vanilla_ids.add((norm_type(ident[0]), ident[1]))
    return _vanilla_ids


class CaseInsensitiveTree:
    """Answers 'does this relative path exist under root' ignoring case, like Wine does for the game."""

    def __init__(self, root: Path | None) -> None:
        self.files: set[str] = set()
        if root is not None and root.is_dir():
            for p in root.rglob("*"):
                if p.is_file():
                    self.files.add(str(p.relative_to(root)).replace("\\", "/").lower())

    def has(self, relpath: str) -> bool:
        return relpath.replace("\\", "/").lower().lstrip("/") in self.files


_game_tree: CaseInsensitiveTree | None = None


def game_tree(game_content: Path | None) -> CaseInsensitiveTree:
    global _game_tree
    if _game_tree is None:
        _game_tree = CaseInsensitiveTree(game_content)
    return _game_tree


def asset_refs(root: ET.Element):
    """(element tag, path) for every element text or attribute value that looks like an asset path."""
    for elem in root.iter():
        values = [elem.text or ""] + list(elem.attrib.values())
        for value in values:
            value = value.strip()
            if value.lower().endswith(ASSET_EXT) and "\n" not in value:
                yield elem.tag, value


def mwm_refs(path: Path) -> list[str]:
    """Texture paths, LOD models and the geometry file (as <path>.mwm) that a .mwm references, read with
    tools/mwm_info.py's parser (kb/assets.md#how-assets-are-referenced). Raises ValueError if it cannot be read."""
    try:
        info = mwm_info.parse(path.read_bytes())
    except (OSError, IndexError, struct.error) as e:
        raise ValueError(str(e)) from e
    refs: set[str] = set()
    for part in info.get("parts", []):
        if part["material"]:
            refs |= {v for v in part["material"]["textures"].values() if v}
    models = [lod["model"] for lod in info.get("lods", []) if lod["model"]]
    if info.get("geometry_asset"):
        models.append(info["geometry_asset"])
    refs |= {m if ".mwm" in m else m + ".mwm" for m in models}
    return sorted(refs)


def image_size(path: Path) -> tuple[int, int] | None:
    data = path.read_bytes()[:65536]
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":  # JPEG: walk segments to a start-of-frame marker
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            length = struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + length
    return None


def check_target(t: Target, report: Report, game_content: Path | None, schema: Path | None) -> None:
    content = t.content
    files = sorted(p for p in content.rglob("*") if p.is_file()) if content.is_dir() else []
    sbc_like = [p for p in files if p.suffix.lower() == ".sbc"]

    roots: dict[Path, ET.Element] = {}
    for f in sbc_like:
        root = check_sbc_file(f, report)
        if root is not None:
            roots[f] = root
    if schema is not None:
        validate_schema(list(roots), schema, report)  # only files that parsed; the rest are already errors
    if t.loose:
        return

    has_code = t.project is not None and any(
        p.suffix == ".cs" and "Content" not in p.relative_to(t.project).parts[:1]
        and not {"obj", "bin"} & set(p.relative_to(t.project).parts)
        for p in t.project.rglob("*.cs"))

    # Script sources: what the game's compiler rejects but the MDK2 analyzer lets through
    if t.project is not None and mdk_type(t.project) == "mod":
        for p in sorted(t.project.rglob("*.cs")):
            if {"obj", "bin"} & set(p.relative_to(t.project).parts):
                continue
            for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if line.lstrip().startswith("#pragma"):
                    report.error(f"{p}:{n}", "#pragma is prohibited in mod scripts: the game refuses to compile "
                                             "the mod (kb/mod-scripting.md)")

    # Layout
    if not (content / "Data").is_dir() and not has_code:
        report.error(content, "no Data/ folder: every mod needs one or it fails to load (LOADED ONLY n/6 PHASES)")
    if t.project is not None and mdk_type(t.project) == "mod":
        missing = [g for g in ("mdk.ini", "mdk.local.ini") if g not in mdk_ignores(t.project)]
        if missing:
            report.error(t.project / "mdk.ini", f"ignores= lacks {', '.join(missing)}: MDK2 then packs it into the "
                                               "deployed mod (mdk.local.ini holds this PC's paths)")
    if t.project is not None:
        for scripts in (content / "Data/Scripts", t.project / "Data/Scripts"):
            if scripts.is_dir():
                report.warn(scripts, "MDK2 generates Data/Scripts/<Project>/ from the project's .cs files; "
                                     "do not create it by hand")
    elif (content / "Data/Scripts").is_dir():
        entries = [p for p in (content / "Data/Scripts").iterdir()]
        if len(entries) != 1 or not entries[0].is_dir():
            report.warn(content / "Data/Scripts", "should hold exactly one folder; each entry compiles as a "
                                                  "separate assembly")
    for f in files:
        relparts = [part.lower() for part in f.relative_to(content).parts[:-1]]
        if f.suffix.lower() == ".mwm" and "models" not in relparts:
            report.error(f, ".mwm must be under a folder named Models or its textures and LODs break")
        if f.suffix.lower() in SOURCE_EXT:
            report.warn(f, "source file inside the mod content would be published; keep it in art/")

    # Duplicate IDs and the SubtypeId prefix
    seen: dict[tuple[str, str, str], Path] = {}
    prefix = mod_prefix()
    vanilla = vanilla_ids(game_content) if prefix and game_content else set()
    additive = {"CategoryClasses", "BlueprintClassEntries"}
    for f, root in roots.items():
        for list_tag, elem, _ in definitions_of(root):
            key = definition_key(list_tag, elem)
            if key is None:
                continue
            if key in seen and list_tag not in additive:
                report.warn(f, f"{key[1]}/{key[2]} in <{key[0]}> is also defined in {rel(seen[key])}; "
                               "the later one silently wins")
            seen.setdefault(key, f)
            if prefix and list_tag not in additive | {"ResearchBlocks", "EntityContainers"}:
                type_id, subtype = key[1], key[2]
                if (type_id, subtype) not in vanilla and not subtype.startswith(prefix):
                    report.warn(f, f"new definition {type_id}/{subtype} does not start with the mod prefix "
                                   f"'{prefix}' (MOD.md)")

    # Asset references
    mod_tree = CaseInsensitiveTree(content)
    gtree = game_tree(game_content)
    for f, root in roots.items():
        for tag, value in asset_refs(root):
            path = value.replace("\\", "/")
            if path.startswith("../"):
                continue  # another mod's asset (..\<workshopId>\...), cannot be checked here
            if mod_tree.has(path):
                continue
            if game_content is not None and (gtree.has(path) or gtree.has("Audio/" + path)):
                continue
            where = "the mod" + (" or the game" if game_content is not None else " (game not found, not checked)")
            report.warn(f, f"<{tag}> {value}: not found in {where}")

    # Textures and LODs referenced from inside models: the game falls back to its own Content, and a texture found
    # in neither renders black (verified here)
    for f in files:
        if f.suffix.lower() != ".mwm":
            continue
        try:
            values = mwm_refs(f)
        except ValueError as e:
            report.error(f, f"cannot read the model: {e}")
            continue
        for value in values:
            if mod_tree.has(value) or (game_content is not None and gtree.has(value)):
                continue
            where = "the mod" + (" or the game" if game_content is not None else " (game not found, not checked)")
            report.warn(f, f"model references {value}: not found in {where}")

    # Localization keys
    resx_keys: set[str] = set()
    for resx in content.glob("Data/Localization/*.resx"):
        try:
            resx_keys |= {d.get("name", "") for d in ET.parse(resx).getroot().iter("data")}
        except ET.ParseError as e:
            report.error(resx, f"not well-formed XML: {e}")
    for f in roots:
        for key in re.findall(r"\{LOC:([^}]+)\}", f.read_text(encoding="utf-8", errors="replace")):
            if key not in resx_keys:
                report.warn(f, f"{{LOC:{key}}} has no entry in Data/Localization/MyTexts*.resx")

    # Thumbnail
    thumb_dir = t.project or content
    thumbs = [p for p in (thumb_dir / "thumb.png", thumb_dir / "thumb.jpg") if p.is_file()]
    if not thumbs:
        report.warn(thumb_dir, "no thumb.png/thumb.jpg: optional on Steam, required on mod.io")
    for thumb in thumbs:
        size = thumb.stat().st_size
        if size >= STEAM_THUMB_MAX:
            report.error(thumb, f"{size / 1024:.0f} KiB; Steam Workshop requires under 1 MB")
        dims = image_size(thumb)
        if dims and (dims[0] < MODIO_THUMB_MIN[0] or dims[1] < MODIO_THUMB_MIN[1]):
            report.warn(thumb, f"{dims[0]}x{dims[1]}; mod.io requires at least 512x288")

    # modinfo.sbmi kept in git
    if t.project is not None:
        mods_dir = se_paths.find().get("mods_dir")
        deployed = mods_dir / t.project.name / "modinfo.sbmi" if mods_dir else None
        kept = content / "modinfo.sbmi"
        if deployed is not None and deployed.is_file():
            if not kept.is_file():
                report.warn(kept, f"published mod: copy {deployed} here so the Workshop link lives in git")
            elif deployed.read_bytes() != kept.read_bytes():
                report.warn(kept, f"differs from the deployed {deployed}; one of them is stale")


# --- schema --------------------------------------------------------------------------------------------------------

def schema_path(explicit: Path | None) -> Path:
    """The XSD to validate with. The published schema uses a type 'guid' it never defines, so xmllint refuses to
    compile it; the cached copy gets that type added (as a plain string)."""
    if explicit:
        return explicit
    if not SCHEMA_CACHE.is_file():
        SCHEMA_CACHE.parent.mkdir(parents=True, exist_ok=True)
        print(f"check_mod: downloading {SCHEMA_URL}", file=sys.stderr)
        with urllib.request.urlopen(SCHEMA_URL, timeout=120) as r:
            text = r.read().decode("utf-8-sig")
        if '<xs:simpleType name="guid">' not in text:
            text = text.replace('<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">',
                                '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">\n'
                                '  <xs:simpleType name="guid"><xs:restriction base="xs:string"/></xs:simpleType>', 1)
        SCHEMA_CACHE.write_text(text, encoding="utf-8")
    return SCHEMA_CACHE


def validate_schema(files: list[Path], schema: Path, report: Report) -> None:
    """One xmllint run for all files: parsing the 16 MB schema dominates the cost."""
    if not files:
        return
    proc = subprocess.run(["xmllint", "--noout", "--schema", str(schema)] + [str(f) for f in files],
                          capture_output=True, text=True)
    if "failed to compile" in proc.stderr:
        report.warn(schema, "schema failed to compile in xmllint; delete tools/.cache/ to re-download it")
        return
    by_path = {str(f): f for f in files}
    for line in proc.stderr.splitlines():
        if line.endswith(("validates", "fails to validate")):
            continue
        if any(fp in line for fp in SCHEMA_FALSE_POSITIVES):
            continue
        path, _, rest = line.partition(":")
        if path in by_path:
            lineno, _, msg = rest.partition(":")
            report.warn(by_path[path], f"line {lineno}: schema: {msg.split(': ', 1)[-1].strip()}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", type=Path, help="mod projects or mod folders (default: all in the repo)")
    ap.add_argument("--loose", action="store_true", help="paths are plain folders of .sbc; file checks only")
    ap.add_argument("--schema", action="store_true", help="validate against the unofficial XSD with xmllint")
    ap.add_argument("--schema-file", type=Path, help="use this XSD instead of downloading one")
    ap.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    ap.add_argument("--quiet", action="store_true", help="print only problems")
    args = ap.parse_args()

    schema = None
    if args.schema or args.schema_file:
        if not shutil.which("xmllint"):
            print("check_mod: --schema needs xmllint (libxml2)", file=sys.stderr)
            return 2
        schema = schema_path(args.schema_file)

    targets = find_targets(args.paths, args.loose)
    if not targets:
        if not args.quiet:
            print("check_mod: no MDK2 mod projects in the repo; nothing to check")
        return 0
    game = se_paths.find().get("content")
    game_content = game if game and game.is_dir() else None

    report = Report()
    for t in targets:
        check_target(t, report, game_content, schema)

    for line in report.errors + report.warnings:
        print(line)
    names = ", ".join(t.name for t in targets)
    if not args.quiet or report.errors or report.warnings:
        print(f"check_mod: {len(report.errors)} error(s), {len(report.warnings)} warning(s) in {names}")
    if report.errors or (args.strict and report.warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
