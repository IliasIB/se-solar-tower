#!/usr/bin/env python3
"""Find vanilla (or mod) SBC definitions, to copy into a mod instead of writing them from memory.

A definition is an element with an <Id> child (<TypeId>/<SubtypeId> elements, or Type=/Subtype= attributes)
at Definitions/<List>/<here> or directly under <Definitions>.
TypeIds are compared without the "MyObjectBuilder_" prefix and case-insensitively.

Usage:
    python3 tools/sbc_find.py --subtype LargeBlockSmallGenerator          # print the definition
    python3 tools/sbc_find.py --subtype SmallGenerator --contains --list  # list matching IDs
    python3 tools/sbc_find.py --type Thrust --list                        # every Thrust subtype
    python3 tools/sbc_find.py --subtype LargeBlockBatteryBlock --wrap > Content/Data/Battery.sbc
    python3 tools/sbc_find.py --text DisplayName_TurretControlBlock       # raw text search, file:line
    python3 tools/sbc_find.py --diff MyMod/Content/Data/Overrides.sbc     # mod overrides vs current vanilla

By default it searches the game's Content/Data (found by tools/se_paths.py) except Prefabs/ (--prefabs);
--root adds folders, --no-game drops the game.
Printed XML is re-serialised: comments and original whitespace are not kept. Read-only. Standard library only.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import se_paths  # noqa: E402

XSI = "http://www.w3.org/2001/XMLSchema-instance"
ET.register_namespace("xsi", XSI)
ET.register_namespace("xsd", "http://www.w3.org/2001/XMLSchema")
VERBOSE = False
ROOT_TAG = ('<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
            'xmlns:xsd="http://www.w3.org/2001/XMLSchema">')


def norm_type(type_id: str) -> str:
    return re.sub(r"^MyObjectBuilder_", "", type_id or "").lower()


def def_id(elem: ET.Element) -> tuple[str, str] | None:
    """(TypeId, SubtypeId) of a definition element, or None if it is not one."""
    id_el = elem.find("Id")
    if id_el is None:
        return None
    if "Type" in id_el.attrib:
        return id_el.get("Type", ""), id_el.get("Subtype", "")
    t, s = id_el.find("TypeId"), id_el.find("SubtypeId")
    if t is None:
        return None
    return (t.text or "").strip(), ((s.text or "") if s is not None else "").strip()


def definitions_of(root: ET.Element):
    """Yield (list element tag, definition element, (TypeId, SubtypeId)) for the definitions in a parsed file.

    Definitions sit at Definitions/<List>/<Definition>, or directly under Definitions for single-definition files
    (animation controllers, Environment). Deeper elements with an <Id> are references (FuelInfo, loot Items), not
    definitions. Checked against every vanilla .sbc on game build 26815036."""
    for child in root:
        ident = def_id(child)
        if ident is not None:
            yield root.tag, child, ident
            continue
        for grandchild in child:
            ident = def_id(grandchild)
            if ident is not None:
                yield child.tag, grandchild, ident


def iter_definitions(path: Path):
    """definitions_of() for a file; files that are not valid XML yield nothing."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        if VERBOSE:
            print(f"sbc_find: skipping {path}: {e}", file=sys.stderr)
        return
    yield from definitions_of(root)


def sbc_files(roots: list[Path], prefabs: bool = False) -> list[Path]:
    """Every .sbc under the roots. Prefabs/ folders (large grid files) are skipped unless asked for."""
    files: list[Path] = []
    for root in roots:
        for p in sorted(root.rglob("*")):
            if not (p.is_file() and p.suffix.lower() == ".sbc"):
                continue
            if not prefabs and "prefabs" in (part.lower() for part in p.relative_to(root).parts[:-1]):
                continue
            files.append(p)
    return files


def pretty(elem: ET.Element) -> str:
    elem = copy.deepcopy(elem)
    ET.indent(elem, space="  ")
    text = ET.tostring(elem, encoding="unicode")
    # A lone element carries its own xmlns:xsi declaration; it is already declared on <Definitions>.
    return text.replace(f' xmlns:xsi="{XSI}"', "")


def wrap(found: list[tuple[str, ET.Element]]) -> str:
    """A complete .sbc with each definition under its original list element (one list element per kind)."""
    root = ET.Element("Definitions")
    lists: dict[str, ET.Element] = {}
    for list_tag, elem in found:
        if list_tag not in lists:
            lists[list_tag] = ET.SubElement(root, list_tag)
        lists[list_tag].append(copy.deepcopy(elem))
    ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="unicode")
    body = re.sub(r"^<Definitions[^>]*>", ROOT_TAG, body, count=1)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + body + "\n"


def matches(ident: tuple[str, str], args) -> bool:
    type_id, subtype = ident
    if args.type and norm_type(type_id) != norm_type(args.type):
        return False
    if args.subtype is not None:
        if args.contains:
            return args.subtype.lower() in subtype.lower()
        return subtype == args.subtype
    return True


def cmd_text(files: list[Path], needle: str) -> int:
    hits = 0
    for f in files:
        for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if needle.lower() in line.lower():
                print(f"{f}:{n}: {line.strip()}")
                hits += 1
    return 0 if hits else 1


def cmd_diff(mod_file: Path, files: list[Path]) -> int:
    vanilla: dict[tuple[str, str], tuple[Path, ET.Element]] = {}
    for f in files:
        for _, elem, (t, s) in iter_definitions(f):
            vanilla.setdefault((norm_type(t), s), (f, elem))
    status = 0
    for _, elem, (t, s) in iter_definitions(mod_file):
        key = (norm_type(t), s)
        if key not in vanilla:
            print(f"== {t}/{s}: new definition (no vanilla counterpart)")
            continue
        src, ref = vanilla[key]
        diff = list(difflib.unified_diff(pretty(ref).splitlines(), pretty(elem).splitlines(),
                                         f"vanilla:{src.name}", f"mod:{mod_file.name}", lineterm=""))
        if diff:
            status = 1
            print(f"== {t}/{s}: differs from vanilla")
            print("\n".join(diff))
        else:
            print(f"== {t}/{s}: identical to vanilla (an override that changes nothing)")
    return status


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--type", help="TypeId, with or without MyObjectBuilder_ (e.g. Thrust, CubeBlock)")
    ap.add_argument("--subtype", help="SubtypeId (exact unless --contains)")
    ap.add_argument("--contains", action="store_true", help="match --subtype as a case-insensitive substring")
    ap.add_argument("--list", action="store_true", help="only list TypeId/SubtypeId and file")
    ap.add_argument("--wrap", action="store_true", help="print a complete .sbc file containing the matches")
    ap.add_argument("--text", help="raw case-insensitive text search across .sbc files")
    ap.add_argument("--diff", type=Path, metavar="MOD_SBC", help="compare a mod's definitions with vanilla")
    ap.add_argument("--root", type=Path, action="append", default=[], help="extra folder to search (repeatable)")
    ap.add_argument("--no-game", action="store_true", help="do not search the game's Content/Data")
    ap.add_argument("--prefabs", action="store_true", help="also search Prefabs/ folders (slow)")
    ap.add_argument("--verbose", action="store_true", help="report files that are not valid XML")
    args = ap.parse_args()
    global VERBOSE
    VERBOSE = args.verbose

    roots = list(args.root)
    if not args.no_game:
        roots.insert(0, se_paths.require("content") / "Data")
    files = sbc_files(roots, args.prefabs)

    if args.text:
        return cmd_text(files, args.text)
    if args.diff:
        return cmd_diff(args.diff, files)
    if not (args.type or args.subtype is not None):
        ap.error("give --type and/or --subtype, or --text, or --diff")

    found: list[tuple[Path, str, ET.Element, tuple[str, str]]] = []
    for f in files:
        for list_tag, elem, ident in iter_definitions(f):
            if matches(ident, args):
                found.append((f, list_tag, elem, ident))
    if not found:
        print("sbc_find: no match", file=sys.stderr)
        return 1
    if args.list:
        for f, list_tag, _, (t, s) in found:
            print(f"{t}/{s or '(empty)'}\t<{list_tag}>\t{f}")
    elif args.wrap:
        print(wrap([(list_tag, elem) for _, list_tag, elem, _ in found]), end="")
    else:
        for f, list_tag, elem, _ in found:
            print(f"<!-- {f} : inside <{list_tag}> -->")
            print(pretty(elem))
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
