"""Where the register being checked lives, and how this repository traces it.

The register tools live in lumilang-interfaces, which every LumiLang repository pins as a submodule. Run from
that pin, they check the superproject: its own `requirements.yml` together with the shared one beside these
tools. Run in lumilang-interfaces itself, they check the shared register alone. `REQTRACE_ROOT` overrides the
choice. The repository's `reqtrace.yml` names it and the directories its markers live in. @req REG-1
"""
import json
import os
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
