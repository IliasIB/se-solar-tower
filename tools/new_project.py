#!/usr/bin/env python3
"""Turn a copy of the framework into a mod, and add MDK2 projects to it.

    init   Once per copy. Writes MOD.md, README.md and STATUS.md from templates/copy/, starts a fresh log/, and
           records which framework commit the copy came from. Refuses to run in the framework repo itself.
    add    Creates an MDK2 project with `dotnet new` (mdk2mod or mdk2pbscript), then writes this machine's
           mdk.local.ini (explicit binarypath and output into the Proton prefix, interactive=DoNothing), creates
           the content folders for a mod, optionally adds the starter session component, and lists the project in
           MOD.md.

Usage:
    python3 tools/new_project.py init --name "Spicy Rounds" --prefix SPR
    python3 tools/new_project.py add mod SpicyRounds [--session]
    python3 tools/new_project.py add pbscript SpicyTurretAI
    python3 tools/new_project.py local-ini SpicyRounds      # rewrite mdk.local.ini (new PC, moved Steam library)

`add` needs the .NET SDK and the MDK2 templates (`dotnet new install Mal.Mdk2.ScriptTemplates`); it says so if they
are missing. The project folder name becomes the mod's folder name in the game and its Workshop identity: pick it
once. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import se_paths  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
TEMPLATES = REPO / "templates"
DEFAULT_FRAMEWORK = REPO.parent / "se-modding"
KINDS = {"mod": "mdk2mod", "pbscript": "mdk2pbscript"}
# Placeholder files the MDK2 mod template ships; they would otherwise be deployed with the mod.
MDK_PLACEHOLDERS = ["Place your code files here", "Content/Other content folders", "Content/Data/SBC files can go here"]
MOD_FOLDERS = ["Content/Data", "Content/Models", "Content/Textures", "Content/Audio"]


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def fill(template: Path, values: dict[str, str]) -> str:
    text = template.read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def framework_origin(framework: Path) -> str:
    if not framework.is_dir():
        return "unknown (framework path not found)"
    proc = run(["git", "-C", str(framework), "rev-parse", "--short", "HEAD"])
    commit = proc.stdout.strip() if proc.returncode == 0 else "uncommitted"
    return f"`{framework}` @ `{commit}`"


def cmd_init(args) -> int:
    framework = Path(args.framework).expanduser().resolve()
    if REPO.resolve() == framework:
        sys.exit("new_project: this is the framework repo itself. Copy it first "
                 "(cp -r ~/Repositories/se-modding ~/Repositories/<mod>), then run init in the copy.")
    if (REPO / "MOD.md").exists() and not args.force:
        sys.exit("new_project: MOD.md already exists; this copy is already a mod (use --force to redo init).")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{1,11}", args.prefix):
        sys.exit("new_project: --prefix must be 2-12 letters/digits, starting with a letter (e.g. SPR)")

    today = dt.date.today().isoformat()
    values = {"MOD_NAME": args.name, "PREFIX": args.prefix + "_", "DATE": today,
              "FRAMEWORK_ORIGIN": framework_origin(framework)}
    for name in ("MOD.md", "README.md", "STATUS.md"):
        (REPO / name).write_text(fill(TEMPLATES / "copy" / name, values), encoding="utf-8")

    log_dir = REPO / "log"
    log_dir.mkdir(exist_ok=True)
    for old in log_dir.glob("*.md"):
        old.unlink()  # the framework's own session log; this copy keeps its own history
    month = today[:7]
    (log_dir / f"{month}.md").write_text(
        f"# {month}\n\nOne entry per working session, newest at the bottom.\n\n"
        f"## {today}: mod created\n\n**Asked:** start the mod \"{args.name}\" from the framework.\n"
        f"**Changed:** `tools/new_project.py init`: MOD.md, README.md, STATUS.md, fresh log.\n"
        f"**Tested:** nothing yet.\n**Left:** add projects (`tools/new_project.py add`), fill in MOD.md.\n",
        encoding="utf-8")
    (REPO / "art").mkdir(exist_ok=True)
    print(f"new_project: initialised mod '{args.name}' (prefix {args.prefix}_). Next: tools/new_project.py add ...")
    return 0


def check_dotnet(template: str) -> None:
    if not shutil.which("dotnet"):
        sys.exit("new_project: the .NET SDK is missing. Fedora: sudo dnf install dotnet-sdk-10.0")
    proc = run(["dotnet", "new", "list", template])
    if proc.returncode != 0 or template not in proc.stdout:
        sys.exit(f"new_project: the MDK2 template '{template}' is not installed. Run:\n"
                 "    dotnet new install Mal.Mdk2.ScriptTemplates")


def write_local_ini(project: Path, kind: str) -> Path:
    paths = se_paths.find()
    bin64 = paths["bin64"]
    output = paths["mods_dir" if kind == "mod" else "scripts_dir"]
    if bin64 is None or output is None:
        sys.exit("new_project: cannot find the game or its data folder; see python3 tools/se_paths.py")
    ini = project / "mdk.local.ini"
    ini.write_text(
        "; This file is local to this machine and is not committed (written by tools/new_project.py).\n"
        "; Paths point into the Proton prefix: see kb/environment.md.\n"
        "[mdk]\n"
        f"output={output}\n"
        f"binarypath={bin64}\n"
        "interactive=DoNothing\n",
        encoding="utf-8")
    if not output.exists():
        print(f"new_project: note: {output} does not exist yet; launch the game once so it creates its data folder")
    return ini


def ignore_mdk_inis(project: Path) -> None:
    """MDK2 packs mdk.ini and mdk.local.ini into the deployed mod unless mdk.ini's `ignores=` lists them; the local
    one holds this machine's absolute paths and would be uploaded with the mod."""
    ini = project / "mdk.ini"
    text = ini.read_text(encoding="utf-8")
    match = re.search(r"^ignores=(.*)$", text, re.M)
    if match is None:
        sys.exit(f"new_project: no ignores= line in {ini}; add mdk.ini,mdk.local.ini to it by hand")
    globs = [g for g in match.group(1).split(",") if g]
    globs += [g for g in ("mdk.ini", "mdk.local.ini") if g not in globs]
    ini.write_text(text[:match.start()] + "ignores=" + ",".join(globs) + text[match.end():], encoding="utf-8")


def namespace_for(name: str) -> str:
    ns = re.sub(r"[^A-Za-z0-9_.]", "", name)
    return ns if ns and not ns[0].isdigit() else "Mod" + ns


def add_to_mod_md(name: str, kind: str) -> None:
    mod_md = REPO / "MOD.md"
    if not mod_md.is_file():
        return
    text = mod_md.read_text(encoding="utf-8")
    target = "Mods/" + name if kind == "mod" else "IngameScripts/local/" + name
    row = f"| `{name}/` | {kind} | `<data>/{target}` |\n"
    marker = "<!-- tools/new_project.py add appends rows here -->\n"
    if row not in text and marker in text:
        mod_md.write_text(text.replace(marker, row + marker), encoding="utf-8")


def cmd_add(args) -> int:
    name, kind = args.name, args.kind
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.]*", name):
        sys.exit("new_project: project name must start with a letter and use only letters, digits, '_' or '.'")
    project = REPO / name
    if project.exists():
        sys.exit(f"new_project: {project} already exists")
    template = KINDS[kind]
    check_dotnet(template)

    proc = run(["dotnet", "new", template, "-n", name, "-o", name], cwd=REPO)
    if proc.returncode != 0:
        sys.exit(f"new_project: dotnet new failed:\n{proc.stdout}{proc.stderr}")

    write_local_ini(project, kind)
    if kind == "mod":
        ignore_mdk_inis(project)
        for placeholder in MDK_PLACEHOLDERS:
            (project / placeholder).unlink(missing_ok=True)
        for folder in MOD_FOLDERS:
            (project / folder).mkdir(parents=True, exist_ok=True)
        if args.session:
            code = (TEMPLATES / "cs/Session.cs").read_text(encoding="utf-8")
            (project / "ModSession.cs").write_text(code.replace("ModNamespace", namespace_for(name)), encoding="utf-8")
    add_to_mod_md(name, kind)

    print(f"new_project: created {kind} project {name}/ (mdk.local.ini written for this machine)")
    print(f"next: cd {name} && dotnet build")
    return 0


def cmd_local_ini(args) -> int:
    project = REPO / args.name
    ini = project / "mdk.ini"
    if not ini.is_file():
        sys.exit(f"new_project: {project} is not an MDK2 project (no mdk.ini)")
    kind = "mod" if re.search(r"^\s*type\s*=\s*mod\b", ini.read_text(encoding="utf-8"), re.M) else "pbscript"
    print(f"new_project: wrote {write_local_ini(project, kind)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="make this copy a mod")
    p.add_argument("--name", required=True, help="the mod's display name")
    p.add_argument("--prefix", required=True, help="SubtypeId prefix, without the trailing underscore")
    p.add_argument("--framework", default=str(DEFAULT_FRAMEWORK), help="the framework repo this was copied from")
    p.add_argument("--force", action="store_true", help="redo init even if MOD.md exists")
    p = sub.add_parser("add", help="add an MDK2 project")
    p.add_argument("kind", choices=sorted(KINDS))
    p.add_argument("name", help="project folder name = the deployed mod/script folder name")
    p.add_argument("--session", action="store_true", help="mods: add templates/cs/Session.cs as ModSession.cs")
    p = sub.add_parser("local-ini", help="rewrite a project's mdk.local.ini for this machine")
    p.add_argument("name")
    args = ap.parse_args()
    return {"init": cmd_init, "add": cmd_add, "local-ini": cmd_local_ini}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
