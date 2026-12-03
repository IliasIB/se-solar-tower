#!/usr/bin/env python3
"""Compare and carry framework-owned files between this repo (a mod copy) and the framework repo.

Framework-owned paths are listed in FRAMEWORK_PATHS below (and in CLAUDE.md). Everything else (MOD.md, README.md,
STATUS.md, log/, project folders, art/) belongs to the copy and is never touched.

    status          list files that differ, exist only here, or exist only in the framework
    diff <path>     unified diff of one file (framework → here)
    pull            framework → here: show what would change; with --apply, copy it
    push            here → framework: show what would change; with --apply, copy it (writes into another repo:
                    only when the user asks, then commit in the framework repo)

Nothing is deleted without --delete: files present on only one side are reported and left alone.

Usage:
    python3 tools/framework_sync.py status [--framework ~/Repositories/se-modding]
    python3 tools/framework_sync.py diff kb/sbc.md
    python3 tools/framework_sync.py pull --apply
    python3 tools/framework_sync.py push --apply kb/ tools/check_mod.py     # limit to some paths

Exit code 0 = in sync (status) or done, 1 = differences found (status, or pull/push without --apply).
Standard library only.
"""

from __future__ import annotations

import argparse
import difflib
import filecmp
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_FRAMEWORK = REPO.parent / "se-modding"
FRAMEWORK_PATHS = ["CLAUDE.md", "kb", "tools", "templates", ".claude", ".github", ".gitignore", ".gitattributes"]
IGNORE_PARTS = {"__pycache__", ".cache", ".venv"}
IGNORE_FILES = {".claude/settings.local.json"}


def files_under(root: Path, limit: list[str]) -> set[str]:
    out: set[str] = set()
    for top in limit:
        base = root / top
        if base.is_file():
            out.add(top)
        elif base.is_dir():
            for p in base.rglob("*"):
                rel = p.relative_to(root).as_posix()
                if p.is_file() and not IGNORE_PARTS & set(p.relative_to(root).parts) and rel not in IGNORE_FILES:
                    out.add(rel)
    return out


def compare(here: Path, there: Path, limit: list[str]):
    a, b = files_under(here, limit), files_under(there, limit)
    changed = sorted(p for p in a & b if not filecmp.cmp(here / p, there / p, shallow=False))
    return changed, sorted(a - b), sorted(b - a)


def normalise_limit(paths: list[str]) -> list[str]:
    if not paths:
        return FRAMEWORK_PATHS
    out = []
    for p in paths:
        p = p.rstrip("/")
        if not any(p == f or p.startswith(f + "/") for f in FRAMEWORK_PATHS):
            sys.exit(f"framework_sync: {p} is not a framework-owned path ({', '.join(FRAMEWORK_PATHS)})")
        out.append(p)
    return out


def copy(src_root: Path, dst_root: Path, rels: list[str]) -> None:
    for rel in rels:
        dst = dst_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_root / rel, dst)
        print(f"  copied {rel}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["status", "diff", "pull", "push"])
    ap.add_argument("paths", nargs="*", help="limit to these framework-owned paths (diff: exactly one file)")
    ap.add_argument("--framework", type=Path, default=DEFAULT_FRAMEWORK, help="the framework repo")
    ap.add_argument("--apply", action="store_true", help="pull/push: actually copy")
    ap.add_argument("--delete", action="store_true", help="pull/push with --apply: also delete files missing at the source")
    args = ap.parse_args()

    framework = args.framework.expanduser().resolve()
    if framework == REPO.resolve():
        sys.exit("framework_sync: this is the framework repo itself; run it from a mod copy")
    if not (framework / "CLAUDE.md").is_file():
        sys.exit(f"framework_sync: {framework} does not look like the framework repo (no CLAUDE.md)")

    if args.cmd == "diff":
        if len(args.paths) != 1:
            ap.error("diff takes exactly one file path")
        rel = args.paths[0]
        a = (framework / rel).read_text(encoding="utf-8", errors="replace").splitlines() if (framework / rel).is_file() else []
        b = (REPO / rel).read_text(encoding="utf-8", errors="replace").splitlines() if (REPO / rel).is_file() else []
        sys.stdout.writelines(line + "\n" for line in
                              difflib.unified_diff(a, b, f"framework/{rel}", f"here/{rel}", lineterm=""))
        return 0 if a == b else 1

    limit = normalise_limit(args.paths)
    changed, only_here, only_there = compare(REPO, framework, limit)

    if args.cmd == "status":
        for label, items in (("differ", changed), ("only in this copy", only_here),
                             ("only in the framework", only_there)):
            for item in items:
                print(f"{label:<22} {item}")
        print(f"framework_sync: {len(changed)} differ, {len(only_here)} only here, {len(only_there)} only in "
              f"the framework ({framework})")
        return 1 if changed or only_here or only_there else 0

    if args.cmd == "pull":
        src, dst, new_at_src, gone_at_src, direction = framework, REPO, only_there, only_here, "framework → here"
    else:
        src, dst, new_at_src, gone_at_src, direction = REPO, framework, only_here, only_there, "here → framework"
    todo = changed + new_at_src
    print(f"{direction}: {len(changed)} changed, {len(new_at_src)} new"
          + (f", {len(gone_at_src)} to delete" if args.delete else f"; {len(gone_at_src)} only at the destination (kept)"))
    for rel in todo:
        print(f"  {'update' if rel in changed else 'add':<6} {rel}")
    if args.delete:
        for rel in gone_at_src:
            print(f"  delete {rel}")
    if not args.apply:
        print("framework_sync: dry run; review with 'diff <path>', then add --apply")
        return 1 if todo or (args.delete and gone_at_src) else 0
    copy(src, dst, todo)
    if args.delete:
        for rel in gone_at_src:
            (dst / rel).unlink()
            print(f"  deleted {rel}")
    print(f"framework_sync: done; commit the result in {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
