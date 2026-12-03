#!/usr/bin/env python3
"""Check every relative Markdown link in the repo.

A link is bad if its target file does not exist, or if it has a `#fragment` that matches no heading in the target
(GitHub's slug rules). External links (http, https, mailto, …) are not fetched — only local structure is checked.

Usage:
    python3 tools/check_links.py [--quiet] [paths...]

Exit code 0 = all links resolve, 1 = at least one broken link. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", "bin", "obj", ".cache"}
# Files whose links only resolve once copied elsewhere (tools/new_project.py init writes them to the repo root).
SKIP_PREFIXES = ("templates/copy/",)

# [text](target) — not ![image](...), and not a reference definition. Targets in <> are unwrapped.
LINK_RE = re.compile(r"(?<!!)\[(?P<text>[^\]\[]*)\]\((?P<target>[^()\s]*(?:\([^()]*\)[^()\s]*)*)\)")
# Fenced code blocks, so examples inside them are not treated as links.
FENCE_RE = re.compile(r"^\s*(```|~~~)")
ATX_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
EXTERNAL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
# <a name="..."> / <a id="..."> and {#custom-id} anchors
HTML_ANCHOR_RE = re.compile(r"<a\s[^>]*\b(?:name|id)\s*=\s*[\"']([^\"']+)[\"']", re.I)
CUSTOM_ID_RE = re.compile(r"\{#([^}]+)\}\s*$")


def slug(text: str) -> str:
    """GitHub's heading-anchor rules: strip formatting, lowercase, spaces to hyphens, drop other punctuation."""
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # link text only
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[*_~]+", "", text)
    text = text.strip().lower()
    text = text.replace(" ", "-")
    text = re.sub(r"[^\w\-À-￿]", "", text)
    return text


def headings_of(path: Path) -> set[str]:
    """Anchors available in a Markdown file: heading slugs (with -1, -2 … for duplicates) plus explicit anchors."""
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    in_fence = False
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return anchors
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for anchor in HTML_ANCHOR_RE.findall(line):
            anchors.add(anchor)
        m = ATX_HEADING_RE.match(line)
        if not m:
            continue
        title = m.group(2)
        custom = CUSTOM_ID_RE.search(title)
        if custom:
            anchors.add(custom.group(1))
            title = CUSTOM_ID_RE.sub("", title)
        base = slug(title)
        if not base:
            continue
        n = seen.get(base, 0)
        seen[base] = n + 1
        anchors.add(base if n == 0 else f"{base}-{n}")
    return anchors


def rel(path: Path) -> Path:
    """Path relative to the repo for display; the path itself when it lies outside (e.g. when testing)."""
    try:
        return path.relative_to(REPO)
    except ValueError:
        return path


def markdown_files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if p.is_file() and p.suffix.lower() == ".md":
            out.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*.md")):
                if not any(part in SKIP_DIRS for part in rel(f).parts) \
                        and not rel(f).as_posix().startswith(SKIP_PREFIXES):
                    out.append(f)
    return out


def links_of(path: Path) -> list[tuple[int, str, str]]:
    """(line number, link text, target) for every inline link outside fenced code."""
    found = []
    in_fence = False
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line = re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), line)  # ignore inline code
        for m in LINK_RE.finditer(line):
            target = m.group("target").strip()
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            found.append((lineno, m.group("text"), target))
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=None, help="files or directories (default: the whole repo)")
    ap.add_argument("--quiet", action="store_true", help="print only problems")
    args = ap.parse_args()

    targets = [Path(p).resolve() for p in args.paths] if args.paths else [REPO]
    files = markdown_files(targets)

    anchor_cache: dict[Path, set[str]] = {}
    problems: list[str] = []
    checked = 0

    for f in files:
        here = rel(f)
        for lineno, text, target in links_of(f):
            if not target or EXTERNAL_RE.match(target) or target.startswith("//"):
                continue
            checked += 1
            path_part, _, fragment = target.partition("#")
            if path_part:
                dest = (f.parent / path_part).resolve()
            else:
                dest = f  # same-file anchor
            where = f"{here}:{lineno}"
            if not dest.exists():
                problems.append(f"{where}: missing target [{text}]({target}) -> {path_part}")
                continue
            if dest.is_dir():
                if fragment:
                    problems.append(f"{where}: fragment on a directory link [{text}]({target})")
                continue
            if fragment and dest.suffix.lower() == ".md":
                if dest not in anchor_cache:
                    anchor_cache[dest] = headings_of(dest)
                if fragment not in anchor_cache[dest]:
                    problems.append(f"{where}: no heading '#{fragment}' in {rel(dest)} [{text}]")

    if problems:
        print(f"check_links: {len(problems)} problem(s) in {len(files)} file(s), {checked} local link(s) checked\n")
        for p in problems:
            print(f"  {p}")
        return 1
    if not args.quiet:
        print(f"check_links: OK — {checked} local link(s) in {len(files)} file(s) all resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
