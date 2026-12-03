#!/usr/bin/env python3
"""Show what matters from the newest Space Engineers log, after the user has played a test session.

The game writes <data>/SpaceEngineers_<date>_<time>.log on every launch, and the renderer a second log,
VRageRender-DirectX11_<date>_<time>.log, with model and texture problems (see kb/testing.md). By default this prints
lines of the main log that look like problems (exceptions, errors, warnings, MOD_* messages) with the stack-trace
lines under them, plus every line mentioning --mod; then the problem lines of the render log of the same launch.
"Missing textures for part(s)" warnings about vanilla models (in the game's Content folder) are only counted: the
game's own models cause dozens of them on every launch.

Usage:
    python3 tools/se_log.py                    # problems in the newest log
    python3 tools/se_log.py --mod SpicyRounds  # also every line naming the mod (case-insensitive)
    python3 tools/se_log.py --list             # available logs, newest last
    python3 tools/se_log.py --all | less       # the whole newest log
    python3 tools/se_log.py --file <path>      # a specific log (e.g. one a player sent); its render log is read too
                                               # if it lies next to it; a VRageRender-*.log alone works as well
    python3 tools/se_log.py --no-render        # main log only

Read-only. Exit code 0 if no problem lines were found (vanilla render warnings do not count), 1 if some were, 2 if there is no log. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import se_paths  # noqa: E402

PROBLEM = re.compile(r"exception|error|warning|MOD_|failed|cannot|can't|not found|crash", re.I)
STACK = re.compile(r"^\s+at |^\s*--- End of")
# Known-harmless noise; extend when a line keeps showing up without meaning anything.
NOISE = re.compile(
    r"Warning: Cannot find or Create the Texture|ERROR_SUCCESS"
    r"|->\s+\w+: (True|False|\d+)\s*$"          # settings dump at startup (HudWarnings: True)
    r"|Downloading https://crashlogs\.keenswh\.com/api/banner/"  # main-menu DLC banners
    r"|Mode not found: \d+x\d+ @"                 # display modes the game probes for
    r"|Error initializing PerformanceCounters"      # Windows counters, absent under Proton
    r"|WarningSign|SuppressedWarnings =|Init (ExceptionHandler|MyHudWarnings|MyMissileLockWarningSystem)\b",
                                                   # block names, world settings, session components
    re.I)


# Render log: what VRage.Render11.dll writes about models and textures (decompiled MyMwmData, MyFileTexture,
# MyFileTextureImageCache, MyGeometryTextureSystem, MyMeshes; kb/testing.md#the-log).
RENDER_PROBLEM = re.compile(r"warning|error|fail|cannot|can't|could not|missing|does not exist|invalid|corrupt"
                            r"|should be", re.I)
RENDER_NOISE = re.compile(r"Texture (EMPTY|ReleaseMissingExtension) with size \d+x\d+ can't fit to file array", re.I)
# Vanilla models without some textures: dozens on every launch. Only these are hidden: a texture missing from a mod
# is reported at the game's Content path, where the game looked last (verified here).
VANILLA = re.compile(r"Missing textures for part\(s\).* in model .*\\SpaceEngineers\\Content\\", re.I)
STAMP = re.compile(r"_(\d{8})_(\d{6})\d*\.log$")


def logs(data_dir: Path, pattern: str = "SpaceEngineers_*.log") -> list[Path]:
    return sorted(data_dir.glob(pattern), key=lambda p: p.stat().st_mtime)


def launch_time(path: Path) -> tuple[str, int] | None:
    """(date, seconds since midnight) from a log's name. The milliseconds after HHMMSS are not zero-padded."""
    m = STAMP.search(path.name)
    if not m:
        return None
    t = m.group(2)
    return m.group(1), int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:6])


def render_log_for(main_log: Path) -> Path | None:
    """The render log of the same launch: same date, started within 10 s after the main log (verified here: ~1 s)."""
    mt = launch_time(main_log)
    if mt is None:
        return None
    best = None
    for p in main_log.parent.glob("VRageRender-DirectX11_*.log"):
        rt = launch_time(p)
        if rt and rt[0] == mt[0] and 0 <= rt[1] - mt[1] <= 10 and (best is None or rt[1] < launch_time(best)[1]):
            best = p
    return best


def scan_render(path: Path, needle: str | None, noise: bool) -> int:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"== {path} ({len(lines)} lines)")
    problems = vanilla = 0
    for n, line in enumerate(lines, 1):
        if not RENDER_PROBLEM.search(line) or (not noise and RENDER_NOISE.search(line)):
            if needle and needle in line.lower():
                print(f"{n:>6}  {line}")
            continue
        if VANILLA.search(line) and not noise:
            vanilla += 1
            continue
        print(f"{n:>6}  {line}")
        problems += 1
    print(f"== {problems} render problem line(s); {vanilla} about vanilla models hidden (--noise shows them)")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", help="also show every line containing this text")
    ap.add_argument("--file", type=Path, help="read this log instead of the newest one")
    ap.add_argument("--list", action="store_true", help="list logs")
    ap.add_argument("--all", action="store_true", help="print the whole log")
    ap.add_argument("--noise", action="store_true", help="do not hide known-harmless lines")
    ap.add_argument("--no-render", action="store_true", help="skip the render log")
    args = ap.parse_args()

    if args.file:
        path = args.file
    else:
        data = se_paths.find().get("data_dir")
        found = logs(data) if data and data.is_dir() else []
        if args.list:
            for p in sorted(found + (logs(data, "VRageRender-DirectX11_*.log") if found else []),
                            key=lambda p: p.stat().st_mtime):
                print(p)
            return 0 if found else 2
        if not found:
            print(f"se_log: no SpaceEngineers_*.log in {data}; has the game been launched?", file=sys.stderr)
            return 2
        path = found[-1]

    needle = args.mod.lower() if args.mod else None
    if path.name.startswith("VRageRender"):
        if args.all:
            print(path.read_text(encoding="utf-8", errors="replace"))
            return 0
        return 1 if scan_render(path, needle, args.noise) else 0

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"== {path} ({len(lines)} lines)")
    if args.all:
        print("\n".join(lines))
        return 0

    problems = 0
    in_trace = False
    for n, line in enumerate(lines, 1):
        if in_trace and STACK.match(line):
            print(f"{n:>6}  {line}")
            continue
        in_trace = False
        is_problem = bool(PROBLEM.search(line)) and (args.noise or not NOISE.search(line))
        if is_problem or (needle and needle in line.lower()):
            print(f"{n:>6}  {line}")
            problems += is_problem
            in_trace = True
    print(f"== {problems} problem line(s)")
    if not args.no_render:
        render = render_log_for(path)
        if render:
            problems += scan_render(render, needle, args.noise)
        else:
            print("== no render log of the same launch found")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
