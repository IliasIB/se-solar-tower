#!/usr/bin/env python3
"""Find the Space Engineers install and its data folder on this machine.

On Linux the game runs under Steam Proton, so its data folder (%APPDATA%\\SpaceEngineers on Windows) lives inside the
game's Wine prefix. Every other tool imports this module instead of hard-coding paths.

Search order for each path: environment variable, then every Steam library listed in libraryfolders.vdf.

    SE_GAME_DIR   the game install folder (contains Bin64/ and Content/)
    SE_DATA_DIR   the data folder (contains Mods/, Saves/, IngameScripts/, the logs)

Usage:
    python3 tools/se_paths.py           # table of every path and whether it exists
    python3 tools/se_paths.py --json    # same, as JSON
    python3 tools/se_paths.py --get data_dir

Read-only. Exit code 0 if the game install was found, 1 otherwise. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

APP_ID = "244850"  # Space Engineers
STEAM_ROOTS = [
    Path.home() / ".local/share/Steam",
    Path.home() / ".steam/steam",
    Path.home() / ".var/app/com.valvesoftware.Steam/.local/share/Steam",  # Flatpak Steam
]
PREFIX_DATA = Path("pfx/drive_c/users/steamuser/AppData/Roaming/SpaceEngineers")


def steam_libraries() -> list[Path]:
    """Every Steam library folder, from each Steam root's libraryfolders.vdf, without duplicates."""
    libs: list[Path] = []
    for root in STEAM_ROOTS:
        vdf = root / "steamapps/libraryfolders.vdf"
        candidates = [root]
        if vdf.is_file():
            candidates += [Path(p) for p in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(errors="replace"))]
        for lib in candidates:
            if (lib / "steamapps").is_dir():
                resolved = lib.resolve()
                if resolved not in libs:
                    libs.append(resolved)
    return libs


def _find_game_dir() -> Path | None:
    if os.environ.get("SE_GAME_DIR"):
        return Path(os.environ["SE_GAME_DIR"]).expanduser()
    for lib in steam_libraries():
        game = lib / "steamapps/common/SpaceEngineers"
        if (game / "Bin64").is_dir():
            return game
    return None


def _find_prefix() -> Path | None:
    """The game's Proton compatdata folder. Steam puts it in the library that holds the game."""
    for lib in steam_libraries():
        compat = lib / "steamapps/compatdata" / APP_ID
        if compat.is_dir():
            return compat
    return None


def _find_data_dir(prefix: Path | None) -> Path | None:
    if os.environ.get("SE_DATA_DIR"):
        return Path(os.environ["SE_DATA_DIR"]).expanduser()
    if prefix is not None:
        return prefix / PREFIX_DATA
    return None


def _find_workshop() -> Path | None:
    for lib in steam_libraries():
        ws = lib / "steamapps/workshop/content" / APP_ID
        if ws.is_dir():
            return ws
    return None


def find() -> dict[str, Path | None]:
    """All known paths. A value is None when it cannot even be guessed; it may be a guess that does not exist yet."""
    game = _find_game_dir()
    prefix = _find_prefix()
    data = _find_data_dir(prefix)
    sdk = None
    for lib in steam_libraries():
        candidate = lib / "steamapps/common/SpaceEngineersModSDK"
        if candidate.is_dir():
            sdk = candidate
    return {
        "game_dir": game,
        "bin64": game / "Bin64" if game else None,
        "content": game / "Content" if game else None,
        "game_tools": game / "Tools" if game else None,
        "prefix": prefix,
        "data_dir": data,
        "mods_dir": data / "Mods" if data else None,
        "scripts_dir": data / "IngameScripts/local" if data else None,
        "storage_dir": data / "Storage" if data else None,
        "workshop_dir": _find_workshop(),
        "mod_sdk": sdk,
    }


def require(name: str) -> Path:
    """One path that must exist; exits with a clear message otherwise. For use by other tools."""
    path = find().get(name)
    if path is None or not path.exists():
        hint = {"game_dir": "SE_GAME_DIR", "data_dir": "SE_DATA_DIR"}.get(name, "SE_GAME_DIR / SE_DATA_DIR")
        sys.exit(f"se_paths: cannot find {name} ({path or 'no candidate'}). Launch the game once, or set {hint}.")
    return path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--get", metavar="NAME", help="print one path (empty if unknown)")
    args = ap.parse_args()

    paths = find()
    if args.get:
        if args.get not in paths:
            print(f"unknown name {args.get!r}; choose from {', '.join(paths)}", file=sys.stderr)
            return 2
        print(paths[args.get] or "")
        return 0 if paths[args.get] else 1
    if args.json:
        print(json.dumps({k: str(v) if v else None for k, v in paths.items()}, indent=2))
    else:
        width = max(len(k) for k in paths)
        for key, path in paths.items():
            state = "missing" if path is None else ("ok" if path.exists() else "not created yet")
            print(f"{key:<{width}}  {state:<15}  {path or '-'}")
    return 0 if paths["game_dir"] else 1


if __name__ == "__main__":
    sys.exit(main())
