#!/usr/bin/env python3
"""Show what matters from the newest Space Engineers log, after the user has played a test session.

The game writes <data>/SpaceEngineers_<date>_<time>.log on every launch (see kb/testing.md). By default this prints
lines that look like problems (exceptions, errors, warnings, MOD_* messages) with the stack-trace lines under them,
plus every line mentioning --mod.

Usage:
    python3 tools/se_log.py                    # problems in the newest log
    python3 tools/se_log.py --mod SpicyRounds  # also every line naming the mod (case-insensitive)
    python3 tools/se_log.py --list             # available logs, newest last
    python3 tools/se_log.py --all | less       # the whole newest log
    python3 tools/se_log.py --file <path>      # a specific log (e.g. one a player sent)

Read-only. Exit code 0 if no problem lines were found, 1 if some were, 2 if there is no log. Standard library only.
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


def logs(data_dir: Path) -> list[Path]:
    return sorted(data_dir.glob("SpaceEngineers_*.log"), key=lambda p: p.stat().st_mtime)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", help="also show every line containing this text")
    ap.add_argument("--file", type=Path, help="read this log instead of the newest one")
    ap.add_argument("--list", action="store_true", help="list logs")
    ap.add_argument("--all", action="store_true", help="print the whole log")
    ap.add_argument("--noise", action="store_true", help="do not hide known-harmless lines")
    args = ap.parse_args()

    if args.file:
        path = args.file
    else:
        data = se_paths.find().get("data_dir")
        found = logs(data) if data and data.is_dir() else []
        if args.list:
            for p in found:
                print(p)
            return 0 if found else 2
        if not found:
            print(f"se_log: no SpaceEngineers_*.log in {data}; has the game been launched?", file=sys.stderr)
            return 2
        path = found[-1]

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"== {path} ({len(lines)} lines)")
    if args.all:
        print("\n".join(lines))
        return 0

    needle = args.mod.lower() if args.mod else None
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
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
