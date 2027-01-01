#!/usr/bin/env python3
"""reqidcheck - is this branch allocating a requirement id another LumiLang register took?

Ids are unique across every LumiLang register: each repository's own, lumilang-interfaces and the private
one. A collision is invisible from inside a branch (each register alone uses the id once), so this reads the
other places an id can live:

  - `ids.json` beside this tool: every public register's ids and, per prefix, the highest number any register
    has used, private ones included; an id at or below that floor was handed out once and is never reused;
  - each register's `requirements.yml` on its default branch, read through the GitHub API;
  - the `requirements.yml` additions of every open pull request in those repositories, except the entries, id
    and title, already in the history this branch shares with one: two branches that hold one allocation do not clash.

    reqidcheck check      the ids this branch adds are free everywhere
    reqidcheck check --every-register    every id this register allocated is; for a run that reads the private ones, on main too
    reqidcheck show       the ids this branch adds
    reqidcheck selftest   break it the ways `check` claims to catch, offline

An id this branch adds is one on a `+  - id: X` line of its diff against the merge base with the branch it
lands on (GITHUB_BASE_REF, else origin/main). The API token comes from LUMILANG_READ_TOKEN, GH_TOKEN or
GITHUB_TOKEN. A public repository's own token, a fork's pull request included, cannot see the registers in NOT_PUBLIC:
without LUMILANG_READ_TOKEN they are named and left to the floor in `ids.json`, which `--every-register` refuses. Exit 0 free, 1 taken, 2 the question could not be asked: "could not check" is not "fine".
@req REG-3
"""
import argparse
import http.client
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import regroot
import yaml

ORG = "lumilang"
REGISTERS = ("lumilang-interfaces", "lumilang-firmware", "lumilang-engine", "lumilang-tools", "lumilang-ha",
             "lumilang-android", "lumilang-web", "private-mcp", "private-requirements", "private-server")
# A register whose repository has another name on GitHub; reqtrace.yml and ids.json keep the register's name.
MOVED = {"lumilang-ha": "lumilang-homeassistant"}
# Registers whose repository is not public. Only these may answer 404, and only to a run without LUMILANG_READ_TOKEN.
NOT_PUBLIC = ("lumilang-android", "lumilang-web", "private-mcp", "private-requirements", "private-server")
ID = r"[A-Z][A-Z0-9]*-?\d+"
ADDED = re.compile(rf"^\+[ \t]*-[ \t]*id:[ \t]*({ID})[ \t]*$", re.M)
ANY = re.compile(rf"^[ \t]*-[ \t]*id:[ \t]*({ID})[ \t]*$", re.M)
ENTRY = re.compile(rf"^[ \t]*-[ \t]*id:[ \t]*({ID})[ \t]*\n(?:(?![ \t]*-[ \t]*id:).*\n)*?[ \t]*title:[ \t]*(.*)$", re.M)
SPLIT = re.compile(r"([A-Z][A-Z0-9]*?)-?(\d+)$")


class CannotAsk(Exception):
    pass


def git(*args, root=None):
    answer = subprocess.run(["git", "-C", str(root or regroot.ROOT), *args], capture_output=True, text=True)
    if answer.returncode:
        raise CannotAsk(f"git {' '.join(args)}: {answer.stderr.strip()}")
    return answer.stdout


def folders_of(text):
    """The folders a register file `include:`s (an include ending in `/`): every `*.yml` in one is a register file, an entry each."""
    try:
        include = (yaml.safe_load(text) or {}).get("include") or []
    except yaml.YAMLError:
        return []
    folders = [one for one in ([include] if isinstance(include, str) else include) if str(one).endswith("/")]
    for one in folders:
        if regroot.folder_fault(one):  # a spelling GitHub's and git's paths would not match: the ids in it could not be compared
            raise CannotAsk(regroot.folder_fault(one))
    if regroot.case_clash(folders):
        raise CannotAsk(regroot.case_clash(folders))
    return folders


def show(ref, path, root):
    answer = subprocess.run(["git", "-C", str(root), "show", f"{ref}:{path}"], capture_output=True, text=True)
    return answer.stdout if answer.returncode == 0 else None


def register_files(ref, root):
    """[(path, text)] of the register at `ref`: requirements.yml, then each file of each folder it includes; [] when it has none.
    A folder with a symlink, a nested folder or a file that is not a plain *.yml in it, or none at all, is refused (CannotAsk)."""
    text = show(ref, "requirements.yml", root)
    if text is None:
        return []
    out = [("requirements.yml", text)]
    for folder in folders_of(text):
        listed = subprocess.run(["git", "-C", str(root), "ls-tree", "-r", "-z", ref, "--", folder], capture_output=True, text=True)
        if listed.returncode:
            raise CannotAsk(f"git ls-tree {ref} -- {folder}: {listed.stderr.strip()}")
        names = []
        for record in filter(None, listed.stdout.split("\0")):
            mode, _, rest = record.partition(" ")
            kind = {"120000": "symlink", "160000": "submodule"}.get(mode, "file")
            name = rest.partition("\t")[2]
            relative = name[len(folder):]
            problem = regroot.member_fault(relative, "dir" if "/" in relative else kind)
            if problem:
                raise CannotAsk(f"{ref}: {folder}{problem}")
            if relative != regroot.FOLDER_NOTE:
                names.append(name)
        if regroot.case_clash(n[len(folder):] for n in names):
            raise CannotAsk(f"{ref}: {folder}{regroot.case_clash(n[len(folder):] for n in names)}")
        if not names:
            raise CannotAsk(f"{ref}: {folder} holds no .yml file, or is missing")
        for name in sorted(names):
            member = show(ref, name, root)
            if member is None:
                raise CannotAsk(f"git show {ref}:{name} failed")
            out.append((name, member))
    return out


def register_text(ref, root=regroot.ROOT):
    return "\n".join(text for _, text in register_files(ref, root))


def added_here(root=regroot.ROOT):
    """Ids this branch adds to its own register (requirements.yml and the files of a folder it includes), against the merge base with its landing branch."""
    base = "origin/" + (os.environ.get("GITHUB_BASE_REF") or "main")
    merge_base = git("merge-base", base, "HEAD", root=root).strip()
    folders = set(folders_of(show("HEAD", "requirements.yml", root) or "")) | set(folders_of(show(merge_base, "requirements.yml", root) or ""))
    return set(ADDED.findall(git("diff", f"{merge_base}...HEAD", "--", "requirements.yml", *sorted(folders), root=root)))


def token():
    for name in ("LUMILANG_READ_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    raise CannotAsk("no token: set LUMILANG_READ_TOKEN, GH_TOKEN or GITHUB_TOKEN")


def fetched(request, opener=urllib.request.urlopen, wait=time.sleep):
    """The answer's text; a dropped connection or a 5xx is asked twice more, a refusal (401, 403, 404) never."""
    for pause in (2, 5, None):
        try:
            with opener(request, timeout=30) as response:
                return response.read().decode()
        except (OSError, http.client.HTTPException) as error:
            if pause is None or getattr(error, "code", 500) < 500:
                raise
            wait(pause)


def api(path, raw=False):
    request = urllib.request.Request(f"https://api.github.com/{path}", headers={
        "Authorization": f"Bearer {token()}", "X-GitHub-Api-Version": "2022-11-28",
        "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json"})
    try:
        body = fetched(request)
    except (OSError, http.client.HTTPException) as error:
        raise CannotAsk(f"GET {path}: {error}") from error
    return body if raw else json.loads(body)


def address(name):
    """The API path of the repository that holds register `name`."""
    return f"repos/{ORG}/{MOVED.get(name, name)}"


def confirm_registers(ask=None, every=False):
    """The registers this run can read. Refuse to judge by a repository nobody works in any more: an archived one still answers,
    with ids that stopped changing."""
    readable = []
    for name in REGISTERS:
        try:
            asked, answer = address(name).removeprefix("repos/"), (ask or api)(address(name))
        except CannotAsk as error:
            if not every and name in NOT_PUBLIC and getattr(error.__cause__, "code", None) == 404 and not os.environ.get("LUMILANG_READ_TOKEN"):
                print(f"reqidcheck: {name} is not public: its ids are checked against the floor in ids.json alone")
                continue
            raise
        if answer["full_name"].lower() != asked.lower():
            raise CannotAsk(f"{asked} is now {answer['full_name']}: name it in MOVED of tools/reqidcheck.py")
        if answer["archived"]:
            raise CannotAsk(f"{asked} is archived: name the repository that holds the {name} register now in MOVED of tools/reqidcheck.py")
        readable.append(name)
    return readable


def every_page(ask, path):
    """Every item of a listing GitHub hands out a hundred at a time."""
    items, page = [], 1
    while True:
        batch = ask(f"{path}per_page=100&page={page}")
        items += batch
        if len(batch) < 100:
            return items
        page += 1


def live_text(name, ask=None):
    """A register's requirements.yml on its default branch with the files of each folder it includes; a folder that cannot be
    listed or read is refused (CannotAsk), never taken for empty."""
    ask = ask or api
    root = ask(f"{address(name)}/contents/requirements.yml", raw=True)
    texts = [root]
    for folder in folders_of(root):
        listing = ask(f"{address(name)}/contents/{folder.rstrip('/')}")
        if not isinstance(listing, list) or len(listing) >= 1000:  # GitHub cuts a directory listing at 1,000 files
            raise CannotAsk(f"{name}: {folder} is not a folder GitHub lists whole (1,000 files is its limit)")
        members = []
        for item in listing:
            problem = regroot.member_fault(item["name"], item.get("type", "file"))
            if problem:
                raise CannotAsk(f"{name}: {folder}{problem}")
            if item["name"] != regroot.FOLDER_NOTE:
                members.append(item)
        if regroot.case_clash(item["name"] for item in members):
            raise CannotAsk(f"{name}: {folder}{regroot.case_clash(item['name'] for item in members)}")
        if not members:
            raise CannotAsk(f"{name}: {folder} holds no .yml file")
        texts += [ask(f"{address(name)}/contents/{item['path']}", raw=True) for item in members]
    return "\n".join(texts), folders_of(root)


def live_ids(skip, registers=REGISTERS, ask=None):
    """{register: ids on its default branch, folders included}, each of `registers` but `skip`."""
    return {name: set(ANY.findall(live_text(name, ask)[0])) for name in registers if name != skip}


def live_folders(registers=REGISTERS, ask=None):
    """{register: the folders its requirements.yml includes}, for the open pull requests' files."""
    return {name: live_text(name, ask)[1] for name in registers}


def entries(ref, root):
    """{id: title} of `ref`'s register, folders included."""
    return dict(ENTRY.findall(register_text(ref, root)))


def carried_ids(head, root):
    """The ids the history this branch shares with the pull request at `head` holds, id and title still the same on both sides:
    one allocation, not two. An entry either side dropped or gave another meaning is not, nor is any of a head never fetched."""
    shared = subprocess.run(["git", "-C", str(root), "merge-base", "--all", head, "HEAD"], capture_output=True, text=True)
    here, theirs = entries("HEAD", root), entries(head, root)
    return {rid for commit in shared.stdout.split() for rid, title in entries(commit, root).items()
            if here.get(rid) == title == theirs.get(rid)}


def open_pull_ids(skip_branch, ask=None, root=regroot.ROOT, repository=regroot.REPOSITORY, registers=REGISTERS, folders=None):
    """{"repo#N": ids its requirements.yml adds} for every open pull request but this branch's own, less what this branch carries of it."""
    ask, out = ask or api, {}
    for name in registers:
        for pull in every_page(ask, f"{address(name)}/pulls?state=open&"):
            if name == repository and pull["head"]["ref"] == skip_branch:
                continue
            for changed in every_page(ask, f"{address(name)}/pulls/{pull['number']}/files?"):
                if changed["filename"] == "requirements.yml" or changed["filename"].startswith(tuple((folders or {}).get(name, ()))):
                    if "patch" not in changed and changed.get("changes"):
                        raise CannotAsk(f"GitHub shows no diff of {changed['filename']} in {name}#{pull['number']}")
                    ids = set(ADDED.findall(changed.get("patch") or ""))
                    key = f"{name}#{pull['number']}"
                    ids = ids - carried_ids(pull["head"]["sha"], root) if ids and name == repository else ids
                    out[key] = out.get(key, set()) | ids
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


def unfloored(mine, floor):
    """The added ids whose prefix has no floor: nothing holds them against a register this run could not read."""
    return sorted(rid for rid in mine if SPLIT.match(rid) and SPLIT.match(rid).group(1) not in floor)


def allocated(table):
    """Ids the split already handed out to a register: moving one between registers allocates nothing."""
    return set().union(*map(set, table.get("registers", {}).values()))


def register_ids(ref, root=regroot.ROOT):
    """Ids in `ref`'s register, folders included; none when it has none (a register new on this branch)."""
    return set(ANY.findall(register_text(ref, root)))


def new_ids(added, table, on_main):
    """What this branch allocates: neither an id the split handed out nor one this register's main holds, which a branch
    stacked on an older one carries after merging main."""
    return added - allocated(table) - on_main


def cmd_check(args):
    table = ids_table()
    moved = added_here() & allocated(table)
    mine = register_ids("HEAD") - allocated(table) if args.every_register else new_ids(added_here(), table, register_ids("origin/main"))
    if moved:
        print(f"reqidcheck: {len(moved)} id(s) this branch adds were allocated at the split and only change register")
    if not mine:
        print("reqidcheck: this branch allocates no new requirement id")
        return 0
    base = "origin/" + (os.environ.get("GITHUB_BASE_REF") or "main")
    own_main = register_ids(base)
    branch = os.environ.get("GITHUB_HEAD_REF") or git("rev-parse", "--abbrev-ref", "HEAD").strip()
    readable = confirm_registers(every=args.every_register)
    if len(readable) < len(REGISTERS) and unfloored(mine, table.get("floor", {})):
        raise CannotAsk(f"{', '.join(unfloored(mine, table.get('floor', {})))}: ids.json has no floor for this prefix, and a register that "
                        "is not public could hold it")
    elsewhere = live_ids(regroot.REPOSITORY, readable)
    elsewhere.update(open_pull_ids(branch, registers=readable, folders=live_folders(readable)))
    found = faults(mine, own_main, table.get("floor", {}), elsewhere)
    for line in found:
        print(f"reqidcheck: {line}")
    if not found:
        print(f"reqidcheck: {', '.join(sorted(mine))} free in {len(readable)} of {len(REGISTERS)} LumiLang registers and their open pull requests")
    return 1 if found else 0


def cmd_show(_args):
    print("\n".join(sorted(added_here())) or "(none)")
    return 0


def merged_pull_cases():
    """(what, rival ids found, rival ids expected) of a branch that merged pull requests, on a small real repository."""
    home, cases = "lumilang-firmware", []
    with tempfile.TemporaryDirectory() as scratch:
        def run(*args):
            return subprocess.run(["git", "-C", scratch, "-c", "user.name=t", "-c", "user.email=t@example.test", *args],
                                  capture_output=True, text=True, check=True).stdout.strip()

        def commit(titles):
            text = "requirements:\n" + "".join(f"  - id: {rid}\n    status: next\n    title: {title}\n" for rid, title in titles.items())
            (Path(scratch) / "requirements.yml").write_text(text)
            run("add", "-A")
            run("commit", "-qm", "register")
            return run("rev-parse", "HEAD")

        def rivals(sha, name=home, branch="one"):
            """The ids a pull request at `sha` adding HW-400 still holds against the branch checked out."""
            def ask(path):
                if path.startswith(f"{address(name)}/pulls?"):
                    return [{"number": 1, "head": {"ref": branch, "sha": sha}}]
                return [{"filename": "requirements.yml", "patch": "+  - id: HW-400\n"}] if "/files" in path else []
            return set().union(*open_pull_ids("train", ask, scratch, home).values())

        run("init", "-qb", "main")
        base = commit({"HW-1": "old"})
        head = commit({"HW-1": "old", "HW-400": "a lamp"})
        newer = commit({"HW-1": "old", "HW-400": "a lamp", "HW-401": "more"})
        run("checkout", "-qb", "other", base)
        other = commit({"HW-1": "old", "HW-400": "a pump"})
        run("checkout", "-qb", "train", head)
        cases += [("a pull request this branch has merged is no rival for its own entry", rivals(head), set()),
                  ("nor is one that went on after this branch took it in", rivals(newer), set()),
                  ("an unrelated one with the same id is", rivals(other), {"HW-400"}),
                  ("one whose head this clone never fetched is", rivals("0" * 40), {"HW-400"}),
                  ("one of another repository is, whatever its head", rivals(head, "lumilang-engine"), {"HW-400"}),
                  ("this branch's own pull request is not", rivals(other, branch="train"), set())]
        run("merge", "-q", "-s", "ours", "-m", "both", other)
        cases += [("two merged ones with one id and two meanings: the dropped meaning is", rivals(other), {"HW-400"}),
                  ("... and the kept one is not", rivals(head), set())]
        commit({"HW-1": "old", "HW-400": "a third meaning"})
        cases += [("a merged one whose id the branch gave another meaning is", rivals(head), {"HW-400"})]
    return cases


def open_pull_clash():
    """What a firmware branch adding HW-500 is told while another open pull request of the firmware's repository adds it too,
    as the last of more changed files than one page of GitHub's answer holds."""
    pulls = [{"number": number, "head": {"ref": branch, "sha": "0" * 40}} for number, branch in ((1, "mine"), (2, "theirs"))]
    files = [{"filename": f"requirements/{number}.md"} for number in range(100)]
    files.append({"filename": "requirements.yml", "patch": "+  - id: HW-500\n"})

    def ask(path):
        if not path.startswith("repos/lumilang/lumilang-firmware/"):
            return []
        page = int(path.rpartition("page=")[2])
        return (files if "/files" in path else pulls)[100 * (page - 1):100 * page]
    return faults({"HW-500"}, set(), {}, open_pull_ids("mine", ask, repository="lumilang-firmware"))


def unreadable_register_cases():
    """(what, the refusal) for each way the firmware's register can be out of reach; an empty refusal is a check that missed it."""
    def refusal(call):
        try:
            call()
        except CannotAsk as error:
            return str(error)
        return ""

    def answering(**changed):
        def ask(path):
            answer = {"full_name": path.removeprefix("repos/"), "archived": False}
            return answer | changed if path.endswith("/lumilang-firmware") else answer
        return ask

    def missing(path):
        raise CannotAsk(f"GET {path}: HTTP Error 404: Not Found")

    def no_diff(path):
        return [{"filename": "requirements.yml", "changes": 9000}] if "/files" in path else [{"number": 1, "head": {"ref": "one", "sha": ""}}]
    kept = {name: os.environ.pop(name) for name in ("LUMILANG_READ_TOKEN", "GH_TOKEN", "GITHUB_TOKEN") if name in os.environ}
    no_token = refusal(confirm_registers)
    os.environ.update(kept)
    return [("no token", no_token), ("a 404", refusal(lambda: confirm_registers(missing))),
            ("an archived repository", refusal(lambda: confirm_registers(answering(archived=True)))),
            ("a renamed repository", refusal(lambda: confirm_registers(answering(full_name="lumilang/elsewhere")))),
            ("a diff GitHub leaves out", refusal(lambda: open_pull_ids("mine", no_diff))),
            ], refusal(lambda: confirm_registers(answering()))


def not_public_cases():
    """(what, registers left out or the refusal, the same expected): a 404 is accepted only of a register that is not public, and only
    from a run without the token that reads it."""
    def hidden(*names):
        def ask(path):
            if path.rpartition("/")[2] in names:
                raise CannotAsk(f"GET {path}: not found") from urllib.error.HTTPError(path, 404, "Not Found", {}, None)
            return {"full_name": path.removeprefix("repos/"), "archived": False}
        return ask

    def left_out(reader_token, *names, every=False):
        kept = os.environ.pop("LUMILANG_READ_TOKEN", None)
        if reader_token:
            os.environ["LUMILANG_READ_TOKEN"] = "x"
        try:
            return sorted(set(REGISTERS) - set(confirm_registers(hidden(*names), every)))
        except CannotAsk:
            return "refused"
        finally:
            os.environ.pop("LUMILANG_READ_TOKEN", None)
            os.environ.update({"LUMILANG_READ_TOKEN": kept} if kept else {})
    return [("without the reading token the registers that are not public are left to the floor", left_out(False, *(address(name).rpartition("/")[2] for name in NOT_PUBLIC)), sorted(NOT_PUBLIC)),
            ("with it, one that answers 404", left_out(True, "private-server"), "refused"),
            ("without it, one that answers 404 in a run of every register", left_out(False, "private-server", every=True), "refused"),
            ("an id whose prefix has no floor is held by nothing", unfloored({"HW-400", "ZZZ-1"}, {"HW": 399}), ["ZZZ-1"]),
            ("a public register that answers 404", left_out(False, "lumilang-engine"), "refused")]


def retry_cases():
    """(what, how it ended and the requests made, the same expected) for each kind of failed request."""
    def asked(*answers):
        answers, made = list(answers), []

        def opener(_request, timeout):
            made.append(timeout)
            answer = answers.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return io.BytesIO(answer)
        try:
            return fetched(None, opener, lambda _seconds: None), len(made)
        except (OSError, http.client.HTTPException):
            return "refused", len(made)

    def status(code):
        return urllib.error.HTTPError("", code, "", {}, None)
    lost = urllib.error.URLError("Temporary failure in name resolution")
    cut = http.client.IncompleteRead(b"")
    return [("a name lookup that fails once is asked again", asked(lost, b"ids"), ("ids", 2)),
            ("a 502 and a cut answer are asked again", asked(status(502), cut, b"ids"), ("ids", 3)),
            ("a third failure is refused", asked(lost, lost, lost, b"ids"), ("refused", 3)),
            *((f"a {code} is refused at once", asked(status(code), b"ids"), ("refused", 1)) for code in (401, 403, 404))]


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
    for what, answer, expect in merged_pull_cases():
        bad += answer != expect
        print(f"{'ok  ' if answer == expect else 'FAIL'} {what}: {sorted(answer)}")
    clash = open_pull_clash()
    bad += clash != ["HW-500: already taken in lumilang-firmware#2"]
    print(f"{'ok  ' if clash == ['HW-500: already taken in lumilang-firmware#2'] else 'FAIL'} two open pull requests of the firmware's repository adding one id: {clash}")
    for what, ending, expect in retry_cases():
        bad += ending != expect
        print(f"{'ok  ' if ending == expect else 'FAIL'} {what}: {ending[0]} after {ending[1]} request(s)")
    for what, answer, expect in not_public_cases():
        bad += answer != expect
        print(f"{'ok  ' if answer == expect else 'FAIL'} {what}: {answer}")
    refused, readable = unreadable_register_cases()
    for what, message in refused:
        bad += not message
        print(f"{'ok  ' if message else 'FAIL'} {what} is refused: {message or 'nothing said'}")
    bad += bool(readable)
    print(f"{'FAIL' if readable else 'ok  '} repositories that answer under their own names are read: {readable or 'yes'}")
    found = ADDED.findall("+  - id: UI-7\n   - id: UI-8\n+  - id: D2\n")
    bad += found != ["UI-7", "D2"]
    print(f"{'ok  ' if found == ['UI-7', 'D2'] else 'FAIL'} an added id line is read from a diff: {found}")
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(prog="reqidcheck", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("show", cmd_show), ("selftest", cmd_selftest)):
        command = sub.add_parser(name)
        command.set_defaults(fn=fn)
        if name == "check":
            command.add_argument("--every-register", action="store_true")
    args = parser.parse_args()
    try:
        sys.exit(args.fn(args))
    except CannotAsk as error:
        print(f"reqidcheck: could not ask: {error}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
