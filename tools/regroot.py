"""Where the register being checked lives, and how this repository traces it.

The register tools live in lumilang-interfaces, which every LumiLang repository pins as a submodule. Run from
that pin, they check the superproject: its own `requirements.yml` together with the shared one beside these
tools. Run in lumilang-interfaces itself, they check the shared register alone. `REQTRACE_ROOT` overrides the
choice. The repository's `reqtrace.yml` names it and the directories its markers live in. @req REG-1
"""
import json
import os
import re
import subprocess
from pathlib import Path

import yaml

SHARED_ROOT = Path(__file__).resolve().parent.parent


def find_root():
    """The checkout whose register is checked: REQTRACE_ROOT, else the superproject of this pin, else this one."""
    forced = os.environ.get("REQTRACE_ROOT")
    if forced:
        return Path(forced).resolve()
    try:
        answer = subprocess.run(["git", "-C", str(SHARED_ROOT), "rev-parse", "--show-superproject-working-tree"],
                                capture_output=True, text=True, timeout=10)
        if answer.returncode == 0 and answer.stdout.strip():
            return Path(answer.stdout.strip()).resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return SHARED_ROOT


ROOT = find_root()
CONFIG_FILE = ROOT / "reqtrace.yml"
CONFIG = (yaml.safe_load(CONFIG_FILE.read_text()) or {}) if CONFIG_FILE.is_file() else {}
REPOSITORY = CONFIG.get("repository") or ROOT.name
# The shared register, unless the checked checkout is the shared register itself.
SHARED = None if ROOT == SHARED_ROOT else SHARED_ROOT
IDS_FILE = SHARED_ROOT / "ids.json"


def foreign_ids():
    """Ids other registers own, from the committed list: references to them resolve, markers to them do not."""
    if not IDS_FILE.is_file():
        return {}
    table = json.loads(IDS_FILE.read_text()).get("registers", {})
    return {name: set(ids) for name, ids in table.items() if name != REPOSITORY}


# An `include:` ending in `/` names a folder of register files. One spelling is accepted, so that reqtrace, register_format,
# reqidcheck (which compares it with the paths git and GitHub print) and leakcheck all mean the same files.
_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
MEMBER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$")
FOLDER_NOTE = "README.md"  # the one other file a folder may hold


def folder_fault(include):
    """Why `include` is not the plain spelling of a folder inside the repository (relative, `a/b/`, no `./`, `//`, `..`), else None."""
    if not isinstance(include, str) or not include.endswith("/"):
        return f"{include!r}: a folder include ends in /"
    parts = include[:-1].split("/")
    if not all(_SEGMENT.fullmatch(part) for part in parts):
        return f"{include!r}: not the plain spelling of a folder inside the repository (relative, a/b/, no ./ or // or .. or spaces)"
    if parts[0] != "requirements" or len(parts) < 2:
        return f"{include!r}: a folder lies under requirements/ (requirements/entries/), where the leak check reads register text"
    return None


def case_clash(names):
    """The first two of `names` that differ only in case (they are one file on a case-insensitive disk), else None."""
    seen = {}
    for name in names:
        if seen.setdefault(name.lower(), name) != name:
            return f"{seen[name.lower()]} and {name} differ only in case"
    return None


def member_fault(name, kind="file"):
    """Why a thing found in a folder is not a register file, else None. `kind`: file, symlink, dir or submodule."""
    if kind != "file":
        return f"{name}: a {'nested folder' if kind == 'dir' else kind}, not a plain *.yml file"
    if name != FOLDER_NOTE and not MEMBER.fullmatch(name):
        return f"{name}: not a plain *.yml file (.yaml, .YML and the like are not read)"
    return None


def folder_files(base, include):
    """([register files], [faults]) of the folder `include` names under `base` on disk: refused when its spelling is not plain,
    when it or a file in it is a symlink, or when something in it is not a plain *.yml file (README.md aside)."""
    fault = folder_fault(include)
    if fault:
        return [], [fault]
    folder = Path(base) / include
    if not folder.is_dir():
        return [], [f"{include}: no such folder"]
    if Path(os.path.realpath(folder)) != Path(os.path.realpath(base)) / include.rstrip("/"):
        return [], [f"{include}: the folder, or a folder above it, is a symlink"]
    files, faults = [], []
    for member in sorted(folder.iterdir()):
        kind = "symlink" if member.is_symlink() else "dir" if member.is_dir() else "file"
        problem = member_fault(member.name, kind)
        if problem:
            faults.append(f"{include}{problem}")
        elif member.name != FOLDER_NOTE:
            files.append(member)
    clash = case_clash(member.name for member in files)
    if clash:
        faults.append(f"{include}{clash}")
    if not files and not faults:
        faults.append(f"{include}: holds no .yml file")
    return files, faults
