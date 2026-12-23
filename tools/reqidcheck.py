#!/usr/bin/env python3
"""reqidcheck - is this branch allocating a requirement id another LumiLang register took?

Ids are unique across every LumiLang register: each repository's own, lumilang-interfaces and the private
one. A collision is invisible from inside a branch (each register alone uses the id once), so this reads the
other places an id can live:

  - `ids.json` beside this tool: every public register's ids and, per prefix, the highest number any register
    has used, private ones included; an id at or below that floor was handed out once and is never reused;
  - each register's `requirements.yml` on its default branch, read through the GitHub API;
  - the `requirements.yml` additions of every open pull request in those repositories, except one whose head this
    branch has merged: a branch that lands several pull requests carries their ids.

    reqidcheck check      the ids this branch adds are free everywhere
    reqidcheck show       the ids this branch adds
    reqidcheck selftest   break it the ways `check` claims to catch, offline

An id this branch adds is one on a `+  - id: X` line of its diff against the merge base with the branch it
lands on (GITHUB_BASE_REF, else origin/main). The API token comes from LUMILANG_READ_TOKEN, GH_TOKEN or
GITHUB_TOKEN. Exit 0 free, 1 taken, 2 the question could not be asked: "could not check" is not "fine".
@req REG-3
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import regroot

ORG = "lumilang"
REGISTERS = ("lumilang-interfaces", "lumilang-firmware", "lumilang-engine", "lumilang-tools", "lumilang-ha",
             "lumilang-android", "private-requirements", "private-server")
ID = r"[A-Z][A-Z0-9]*-?\d+"
ADDED = re.compile(rf"^\+[ \t]*-[ \t]*id:[ \t]*({ID})[ \t]*$", re.M)
ANY = re.compile(rf"^[ \t]*-[ \t]*id:[ \t]*({ID})[ \t]*$", re.M)
SPLIT = re.compile(r"([A-Z][A-Z0-9]*?)-?(\d+)$")


class CannotAsk(Exception):
    pass


def git(*args):
    answer = subprocess.run(["git", "-C", str(regroot.ROOT), *args], capture_output=True, text=True)
    if answer.returncode:
        raise CannotAsk(f"git {' '.join(args)}: {answer.stderr.strip()}")
    return answer.stdout


def added_here():
    """Ids this branch adds to its own requirements.yml, against the merge base with its landing branch."""
    base = "origin/" + (os.environ.get("GITHUB_BASE_REF") or "main")
    merge_base = git("merge-base", base, "HEAD").strip()
    return set(ADDED.findall(git("diff", f"{merge_base}...HEAD", "--", "requirements.yml")))


def token():
    for name in ("LUMILANG_READ_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    raise CannotAsk("no token: set LUMILANG_READ_TOKEN, GH_TOKEN or GITHUB_TOKEN")


def api(path, raw=False):
    request = urllib.request.Request(f"https://api.github.com/{path}", headers={
        "Authorization": f"Bearer {token()}", "X-GitHub-Api-Version": "2022-11-28",
        "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode()
    except (urllib.error.URLError, OSError) as error:
        raise CannotAsk(f"GET {path}: {error}")
    return body if raw else json.loads(body)


def live_ids(skip):
    """{register: ids on its default branch}, every register but `skip`."""
    return {name: set(ANY.findall(api(f"repos/{ORG}/{name}/contents/requirements.yml", raw=True)))
            for name in REGISTERS if name != skip}


def contains(head):
    """This branch holds the commit `head`; a commit this clone never fetched is not held."""
    return subprocess.run(["git", "-C", str(regroot.ROOT), "merge-base", "--is-ancestor", head, "HEAD"], capture_output=True).returncode == 0


def own_pull(repository, pull, skip_branch, held=contains):
    """The pull request is this branch's own, or this branch has merged its head: its ids are then this branch's, not a rival's."""
    return repository == regroot.REPOSITORY and (pull["head"]["ref"] == skip_branch or held(pull["head"]["sha"]))


def open_pull_ids(skip_branch):
    """{"repo#N": ids its requirements.yml adds} for every open pull request but this branch's own and those it has merged."""
    out = {}
    for name in REGISTERS:
        for pull in api(f"repos/{ORG}/{name}/pulls?state=open&per_page=100"):
            if own_pull(name, pull, skip_branch):
                continue
            for changed in api(f"repos/{ORG}/{name}/pulls/{pull['number']}/files?per_page=100"):
                if changed["filename"] == "requirements.yml":
                    out[f"{name}#{pull['number']}"] = set(ADDED.findall(changed.get("patch") or ""))
    return out


def faults(mine, own_main, floor, elsewhere):
    """Why each id in `mine` is taken: already defined elsewhere, or at or below its prefix's floor."""
    out = []
    for rid in sorted(mine):
        for where, ids in sorted(elsewhere.items()):
            if rid in ids:
                out.append(f"{rid}: already taken in {where}")
        match = SPLIT.match(rid)
        if match and rid not in own_main and int(match.group(2)) <= floor.get(match.group(1), 0):
            out.append(f"{rid}: at or below {match.group(1)}'s floor {floor[match.group(1)]} in ids.json; "
                       f"take {match.group(1)}-{floor[match.group(1)] + 1} or above")
    return out


def ids_table():
    if not regroot.IDS_FILE.is_file():
        raise CannotAsk(f"{regroot.IDS_FILE} is missing")
    return json.loads(regroot.IDS_FILE.read_text())


def allocated(table):
    """Ids the split already handed out to a register: moving one between registers allocates nothing."""
    return set().union(*map(set, table.get("registers", {}).values()))


def register_ids(ref):
    """Ids in `ref`'s requirements.yml; none when it has none (a register new on this branch)."""
    shown = subprocess.run(["git", "-C", str(regroot.ROOT), "show", f"{ref}:requirements.yml"], capture_output=True, text=True)
    return set(ANY.findall(shown.stdout)) if shown.returncode == 0 else set()


def new_ids(added, table, on_main):
    """What this branch allocates: neither an id the split handed out nor one this register's main holds, which a branch
    stacked on an older one carries after merging main."""
    return added - allocated(table) - on_main


def cmd_check(_args):
    table = ids_table()
    moved = added_here() & allocated(table)
    mine = new_ids(added_here(), table, register_ids("origin/main"))
    if moved:
        print(f"reqidcheck: {len(moved)} id(s) this branch adds were allocated at the split and only change register")
    if not mine:
        print("reqidcheck: this branch allocates no new requirement id")
        return 0
    base = "origin/" + (os.environ.get("GITHUB_BASE_REF") or "main")
    own_main = register_ids(base)
    branch = os.environ.get("GITHUB_HEAD_REF") or git("rev-parse", "--abbrev-ref", "HEAD").strip()
    elsewhere = live_ids(regroot.REPOSITORY)
    elsewhere.update(open_pull_ids(branch))
    found = faults(mine, own_main, table.get("floor", {}), elsewhere)
    for line in found:
        print(f"reqidcheck: {line}")
    if not found:
        print(f"reqidcheck: {', '.join(sorted(mine))} free in every LumiLang register and open pull request")
    return 1 if found else 0


def cmd_show(_args):
    print("\n".join(sorted(added_here())) or "(none)")
    return 0


def cmd_selftest(_args):
    """Each way `faults` claims to catch a collision, shown caught; and a free id shown free."""
    floor = {"HW": 197, "D": 2}
    cases = [
        ("taken in another register", {"HW-300"}, set(), {"lumilang-ha": {"HW-300"}}, True),
        ("taken by an open pull request", {"HW-301"}, set(), {"lumilang-engine#4": {"HW-301"}}, True),
        ("at or below the floor (a private or retired id)", {"HW-12"}, set(), {}, True),
        ("free above the floor", {"HW-302"}, set(), {"lumilang-ha": {"HW-300"}}, False),
        ("already on this register's own main", {"HW-12"}, {"HW-12"}, {}, False),
        ("a prefix with no number dash", {"D2"}, set(), {}, True),
    ]
    bad = 0
    for what, mine, own, elsewhere, expect in cases:
        caught = bool(faults(mine, own, floor, elsewhere))
        bad += caught != expect
        print(f"{'ok  ' if caught == expect else 'FAIL'} {what}: {'caught' if caught else 'free'}")
    moved = {"HW-12", "HW-400"} - allocated({"registers": {"lumilang-ha": ["HW-12"], "lumilang-engine": ["UI-1"]}})
    bad += moved != {"HW-400"}
    print(f"{'ok  ' if moved == {'HW-400'} else 'FAIL'} an id the split allocated only moves; a new one is checked: {sorted(moved)}")
    carried = new_ids({"HW-215", "HW-401"}, {}, {"HW-215"})
    bad += carried != {"HW-401"}
    print(f"{'ok  ' if carried == {'HW-401'} else 'FAIL'} an id main holds, carried by a merge of main, is not allocated: {sorted(carried)}")
    here, merged = regroot.REPOSITORY, {"head": {"ref": "one", "sha": "aaa"}}
    for what, answer, expect in [
            ("a pull request whose head this branch has merged is no rival", own_pull(here, merged, "train", {"aaa"}.__contains__), True),
            ("one whose newer head it has not merged still is", own_pull(here, merged, "train", {"bbb"}.__contains__), False),
            ("one of another repository always is", own_pull("another", merged, "one", {"aaa"}.__contains__), False)]:
        bad += answer != expect
        print(f"{'ok  ' if answer == expect else 'FAIL'} {what}")
    found = ADDED.findall("+  - id: UI-7\n   - id: UI-8\n+  - id: D2\n")
    bad += found != ["UI-7", "D2"]
    print(f"{'ok  ' if found == ['UI-7', 'D2'] else 'FAIL'} an added id line is read from a diff: {found}")
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(prog="reqidcheck", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("show", cmd_show), ("selftest", cmd_selftest)):
        sub.add_parser(name).set_defaults(fn=fn)
    args = parser.parse_args()
    try:
        sys.exit(args.fn(args))
    except CannotAsk as error:
        print(f"reqidcheck: could not ask: {error}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
