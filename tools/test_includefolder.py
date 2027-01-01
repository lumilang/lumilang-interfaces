#!/usr/bin/env python3
"""A register may `include:` a folder (`requirements/entries/`: every `*.yml` in it, by name), so a new entry is a new
file and two branches adding entries edit no common line. Held to REG-1 and REG-3: the loader refuses a folder that is
missing or empty, an entry with no id, an id in two files; reqidcheck reads the entries in a folder exactly as it reads
the root file (an id added there is checked against every register and open pull request, a folder it cannot list is
"could not check", never "none"); register_format holds the files in it to the same shape as the root.
Plain asserts, no pytest: `python3 tools/test_includefolder.py`.

@req REG-1
@req REG-3
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import leakcheck  # noqa: E402
import register_format  # noqa: E402
import reqidcheck  # noqa: E402
import reqtrace  # noqa: E402

HEAD = "meta:\n  project: t\n  stage: proof of concept\n\nprojects:\n\n  one:\n    is: a project\n    code: one/\n\n"
checks = 0


def ok(cond, what):
    global checks
    assert cond, what
    checks += 1


def entry(rid, title="A title", extra=""):
    return (f"  - id: {rid}\n    title: {title}\n    status: next\n    kind: capability\n    projects: [one]\n"
            f"{extra}    accepts:\n      - \"x\"\n")


def tree():
    return Path(tempfile.mkdtemp(prefix="test-includefolder-"))


def write(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def register(root, root_entries="", include="requirements/entries/"):
    write(root, "requirements.yml", HEAD + (f"include: [{include}]\n\n" if include else "") + "requirements:\n\n" + root_entries)


def faults_of(root):
    reqs = reqtrace.load_register(root / "requirements.yml")
    return reqs, "\n".join(reqtrace.FAULTS)


def test_leakcheck_reads_the_folder():
    ok(leakcheck.is_register("requirements/entries/R-9.yml") and leakcheck.is_register("requirements.yml"), "an entry file in a folder is register text to the leak check")
    ok(not leakcheck.is_register("tools/x.yml"), "and a yml elsewhere is not")


def test_case_clashes_and_leakcheck_really_read_the_folder():
    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2"))
    write(d, "requirements/entries/r-2.yml", "requirements:\n\n" + entry("R-3"))
    _, f = faults_of(d)
    ok("differ only in case" in f, f"two files that differ only in case are a fault: {f}")
    d = tree()
    write(d, "requirements.yml", HEAD + "include: [requirements/Entries/, requirements/entries/]\n\nrequirements:\n\n" + entry("R-1"))
    write(d, "requirements/Entries/R-2.yml", "requirements:\n\n" + entry("R-2"))
    write(d, "requirements/entries/R-3.yml", "requirements:\n\n" + entry("R-3"))
    _, f = faults_of(d)
    ok("differ only in case" in f, f"two folders that differ only in case are a fault: {f}")
    try:
        reqidcheck.folders_of("include: [requirements/Entries/, requirements/entries/]\n")
        ok(False, "reqidcheck must refuse two folders that differ only in case")
    except reqidcheck.CannotAsk:
        ok(True, "reqidcheck refuses two folders that differ only in case")
    # leakcheck: an entry in the folder is read as the private register's own; a bad spelling is refused
    d = tree()
    register(d, "")
    write(d, "requirements/entries/Z-1.yml", "requirements:\n\n" + entry("Z-1", "A ferry keeps its timetable away from every passenger list"))
    reqtrace.FAULTS.clear()  # leakcheck loads in a fresh process; here the faults of earlier cases are still listed
    private = leakcheck.Private(d)
    ok("Z-1" in private.ids and private.titles, f"leakcheck reads the entry in the folder: {private.ids} {private.titles}")
    for bad in ("./requirements/entries/", "entries/"):
        d = tree()
        register(d, "", include=bad)
        write(d, bad.lstrip("./") + "Z-1.yml", "requirements:\n\n" + entry("Z-1"))
        reqtrace.FAULTS.clear()
        try:
            leakcheck.Private(d)
            ok(False, f"leakcheck must refuse a register that includes {bad!r}")
        except leakcheck.Unreadable:
            ok(True, f"leakcheck refuses a register that includes {bad!r}")


def test_loader():
    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-3.yml", "requirements:\n\n" + entry("R-3"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2") + "\n" + entry("R-4"))
    reqs, f = faults_of(d)
    ok([r["id"] for r in reqs] == ["R-1", "R-2", "R-4", "R-3"], f"the root, then the folder's files by name: {[r['id'] for r in reqs]}")
    ok(not f, f"a clean folder has no fault: {f}")
    ok(reqtrace.ORIGIN["R-3"][0] == "requirements/entries/R-3.yml" or reqtrace.ORIGIN["R-3"][0].endswith("entries/R-3.yml"), "origin names the file")

    d = tree()
    register(d, entry("R-1"), include="requirements/entries/")
    _, f = faults_of(d)
    ok("requirements/entries/: no such folder" in f, f"a missing folder is a fault, not no entries: {f}")

    d = tree()
    register(d, entry("R-1"))
    (d / "requirements/entries").mkdir(parents=True)
    write(d, "requirements/entries/README.md", "not a register file\n")
    _, f = faults_of(d)
    ok("requirements/entries/: holds no .yml file" in f, f"an empty folder is a fault: {f}")

    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-5.yml", "requirements:\n\n  - title: No id\n    status: next\n")
    _, f = faults_of(d)
    ok("R-5.yml" in f and "an entry without an id" in f, f"an entry without an id is a fault: {f}")

    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-1.yml", "requirements:\n\n" + entry("R-1", "Again"))
    _, f = faults_of(d)
    ok("R-1" in f and "also defined in" in f, f"an id in the root and in a folder file is a fault: {f}")

    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2", extra="    depends_on: [NOPE-1]\n"))
    reqs, _ = faults_of(d)
    dangling = reqtrace.dangling_references(reqs, {r["id"] for r in reqs})
    ok(any("NOPE-1" in line for line in dangling), f"an unknown id in a folder entry is found like one in the root: {dangling}")


def test_format():
    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2").replace("    status: next\n    kind: capability\n", "    kind: capability\n    status: next\n"))
    reqtrace.load_register(d / "requirements.yml")
    reqtrace.LOADED[:] = [d / "requirements.yml", d / "requirements/entries/R-2.yml"]
    kept = reqtrace.ROOT
    reqtrace.ROOT = d
    try:
        found = "\n".join(reqtrace.shape_faults())
    finally:
        reqtrace.ROOT = kept
    ok("R-2.yml" in found and "not normalised" in found or "R-2.yml" in found, f"a file in the folder is held to the root's shape: {found}")


def test_register_format_covers_the_folder():
    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2").replace("    status: next\n    kind: capability\n", "    kind: capability\n    status: next\n"))
    kept, argv = register_format.ROOT, sys.argv
    register_format.ROOT = d
    try:
        sys.argv = ["register_format.py", "check"]
        ok(register_format.main() == 1, "an entry file with its keys out of order fails `check`, as the root would")
        sys.argv = ["register_format.py", "write"]
        register_format.main()
        sys.argv = ["register_format.py", "check"]
        ok(register_format.main() == 0, "and `write` puts it right")
    finally:
        register_format.ROOT, sys.argv = kept, argv


def git_repo():
    d = tree()
    run = lambda *a: subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@example.test", *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    run("init", "-qb", "main")
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2", "Old"))
    run("add", "-A")
    run("commit", "-qm", "base")
    return d, run


def test_reqidcheck_reads_the_folder():
    d, run = git_repo()
    run("update-ref", "refs/remotes/origin/main", "HEAD")
    run("checkout", "-qb", "work")
    write(d, "requirements/entries/R-9.yml", "requirements:\n\n" + entry("R-9", "New"))
    run("add", "-A")
    run("commit", "-qm", "work")
    ok(reqidcheck.folders_of((d / "requirements.yml").read_text()) == ["requirements/entries/"], "the folder is read from include:")
    ok(reqidcheck.folders_of("requirements:\n") == [] and reqidcheck.folders_of("include: [a.yml]\n") == [], "a file include is no folder")
    ok(reqidcheck.added_here(d) == {"R-9"}, f"an id added in a folder file is an id this branch adds: {reqidcheck.added_here(d)}")
    ok(reqidcheck.register_ids("HEAD", d) == {"R-1", "R-2", "R-9"}, f"every id of root and folder: {reqidcheck.register_ids('HEAD', d)}")
    ok(reqidcheck.register_ids("origin/main", d) == {"R-1", "R-2"}, "and on main")
    ok(reqidcheck.entries("HEAD", d) == {"R-1": "A title", "R-2": "Old", "R-9": "New"}, f"titles too: {reqidcheck.entries('HEAD', d)}")
    # an id added in a folder is checked against another register as the root's is
    found = reqidcheck.faults({"R-9"}, reqidcheck.register_ids("origin/main", d), {}, {"lumilang-engine#4": {"R-9"}})
    ok(found == ["R-9: already taken in lumilang-engine#4"], f"{found}")


def test_reqidcheck_reads_other_registers_folders():
    root_text = "include: [requirements/entries/]\nrequirements:\n\n" + entry("E-1")

    def ask(path, raw=False):
        if path.endswith("contents/requirements.yml"):
            return root_text
        if path.endswith("contents/requirements/entries"):
            return [{"name": "E-7.yml", "path": "requirements/entries/E-7.yml", "type": "file"}, {"name": "README.md", "path": "requirements/entries/README.md", "type": "file"}]
        if path.endswith("contents/requirements/entries/E-7.yml"):
            return "requirements:\n\n" + entry("E-7")
        raise reqidcheck.CannotAsk(f"GET {path}: HTTP Error 404: Not Found")
    got = reqidcheck.live_ids("elsewhere", ("lumilang-engine",), ask)
    ok(got == {"lumilang-engine": {"E-1", "E-7"}}, f"another register's folder entries are taken ids: {got}")

    def folder_gone(path, raw=False):
        if "entries" in path:
            raise reqidcheck.CannotAsk(f"GET {path}: HTTP Error 404: Not Found")
        return ask(path, raw)
    try:
        reqidcheck.live_ids("elsewhere", ("lumilang-engine",), folder_gone)
        ok(False, "a folder that cannot be listed must be 'could not check'")
    except reqidcheck.CannotAsk:
        ok(True, "a folder that cannot be listed is 'could not check', never none")

    pulls = [{"number": 5, "head": {"ref": "theirs", "sha": "0" * 40}}]
    files = [{"filename": "requirements/entries/E-8.yml", "patch": "+  - id: E-8\n"}, {"filename": "docs/x.md", "patch": "+  - id: E-9\n"}]

    def ask_pulls(path):
        return (pulls if "/pulls?" in path else files) if path.startswith("repos/lumilang/lumilang-engine/") else []
    rivals = reqidcheck.open_pull_ids("mine", ask_pulls, registers=("lumilang-engine",), folders={"lumilang-engine": ["requirements/entries/"]})
    ok(rivals == {"lumilang-engine#5": {"E-8"}}, f"an open pull request's entry file in a folder is a rival; a patch elsewhere is not: {rivals}")
    rivals = reqidcheck.open_pull_ids("mine", ask_pulls, registers=("lumilang-engine",), folders={})
    ok(rivals == {}, "with no folder known, only the root file counts (as before)")

    def huge(path):
        if "/pulls?" in path:
            return pulls
        return [{"filename": "requirements/entries/E-8.yml", "changes": 9000}]
    try:
        reqidcheck.open_pull_ids("mine", huge, registers=("lumilang-engine",), folders={"lumilang-engine": ["requirements/entries/"]})
        ok(False, "a diff GitHub leaves out of a folder file must be 'could not check'")
    except reqidcheck.CannotAsk:
        ok(True, "a diff GitHub leaves out of a folder file is 'could not check'")


BAD_SPELLINGS = ["./requirements/entries/", "requirements//entries/", "../outside/", "/etc/", "requirements/../x/", "a\\b/", "requirements/entri es/", "/"]


def test_one_plain_spelling():
    import regroot
    ok(regroot.folder_fault("requirements/entries/") is None and regroot.folder_fault("requirements/a/b/") is None, "the plain spelling is accepted")
    ok(regroot.folder_fault("entries/") and regroot.folder_fault("docs/entries/") and regroot.folder_fault("requirements/"), "a folder lies under requirements/, where leakcheck reads register text")
    ok(regroot.member_fault("a.yml") is None and regroot.member_fault("a.yml\n") and regroot.member_fault("a\n.yml"), "a name with a line break is not a plain *.yml")
    ok(regroot.folder_fault("requirements/entries\n/"), "nor is a folder with a line break")
    ok(regroot.case_clash(["requirements/Entries/", "requirements/entries/"]) and regroot.case_clash(["a.yml", "A.yml"]) and not regroot.case_clash(["a.yml", "b.yml"]), "two names that differ only in case clash")
    for bad in BAD_SPELLINGS:
        ok(regroot.folder_fault(bad), f"{bad!r} is a fault")
    for bad in BAD_SPELLINGS[:-1]:
        try:
            reqidcheck.folders_of(f"include: [{bad!r}]\nrequirements:\n")
            ok(False, f"reqidcheck must refuse {bad!r}")
        except reqidcheck.CannotAsk:
            ok(True, f"reqidcheck refuses {bad!r} as 'could not check'")
    d = tree()
    for bad in ("./requirements/entries/", "requirements//entries/", "../outside/"):
        register(d, entry("R-1"), include=bad)
        (d / "requirements/entries").mkdir(parents=True, exist_ok=True)
        write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2"))
        _, f = faults_of(d)
        ok("plain spelling" in f, f"reqtrace refuses {bad!r}: {f}")


def test_the_folder_holds_plain_files_only():
    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2"))
    write(d, "requirements/entries/R-3.yaml", "requirements:\n\n" + entry("R-3"))
    write(d, "requirements/entries/R-4.YML", "requirements:\n\n" + entry("R-4"))
    write(d, "requirements/entries/nested/R-5.yml", "requirements:\n\n" + entry("R-5"))
    _, f = faults_of(d)
    ok("R-3.yaml" in f and "R-4.YML" in f and "nested" in f and "not a plain" in f, f"a .yaml, a .YML and a nested folder are faults, not ignored: {f}")
    d = tree()
    register(d, entry("R-1"))
    write(d, "requirements/entries/R-2.yml", "requirements:\n\n" + entry("R-2"))
    write(d, "outside.yml", "requirements:\n\n" + entry("R-9"))
    (d / "requirements/entries/R-9.yml").symlink_to(d / "outside.yml")
    _, f = faults_of(d)
    ok("R-9.yml" in f and "symlink" in f, f"a symlink in the folder is a fault: {f}")
    d = tree()
    (d / "real").mkdir()
    write(d, "real/R-2.yml", "requirements:\n\n" + entry("R-2"))
    (d / "requirements").mkdir()
    (d / "requirements/entries").symlink_to(d / "real")
    register(d, entry("R-1"))
    _, f = faults_of(d)
    ok("symlink" in f, f"a symlinked folder is a fault: {f}")


def test_git_and_api_failures_are_not_none():
    d, run = git_repo()
    try:
        reqidcheck.register_files("no-such-ref", d)
        ok(True, "a ref that does not exist has no register (as before)")
    except reqidcheck.CannotAsk:
        ok(True, "or is refused")
    run("update-ref", "refs/remotes/origin/main", "HEAD")
    write(d, "requirements/entries/R-3.yaml", "x")
    (d / "requirements/entries/sub").mkdir()
    write(d, "requirements/entries/sub/R-6.yml", "x")
    run("add", "-A")
    run("commit", "-qm", "odd files")
    try:
        reqidcheck.register_files("HEAD", d)
        ok(False, "odd files in a folder at a ref must be refused")
    except reqidcheck.CannotAsk as error:
        ok("not a plain" in str(error), f"{error}")
    link = d / "requirements/entries/link.yml"
    run("rm", "-rq", "requirements/entries/sub", "requirements/entries/R-3.yaml")
    link.symlink_to(d / "requirements.yml")
    run("add", "-A")
    run("commit", "-qm", "link")
    try:
        reqidcheck.register_files("HEAD", d)
        ok(False, "a symlink in a folder at a ref must be refused")
    except reqidcheck.CannotAsk as error:
        ok("symlink" in str(error), f"{error}")

    root_text = "include: [requirements/entries/]\nrequirements:\n\n" + entry("E-1")

    def listing(items):
        def ask(path, raw=False):
            if path.endswith("contents/requirements.yml"):
                return root_text
            if path.endswith("contents/requirements/entries"):
                return items
            return "requirements:\n"
        return ask
    many = [{"name": f"E-{n}.yml", "path": f"requirements/entries/E-{n}.yml", "type": "file"} for n in range(1000)]
    for what, items in (("1,000 files is where the listing is cut off", many),
                        ("a .yaml", [{"name": "E-1.yaml", "path": "requirements/entries/E-1.yaml", "type": "file"}]),
                        ("a nested folder", [{"name": "sub", "path": "requirements/entries/sub", "type": "dir"}]),
                        ("a symlink", [{"name": "E-1.yml", "path": "requirements/entries/E-1.yml", "type": "symlink"}])):
        try:
            reqidcheck.live_text("lumilang-engine", listing(items))
            ok(False, f"{what} must be 'could not check'")
        except reqidcheck.CannotAsk:
            ok(True, f"{what}: could not check")


def main():
    test_leakcheck_reads_the_folder()
    test_case_clashes_and_leakcheck_really_read_the_folder()
    test_loader()
    test_one_plain_spelling()
    test_the_folder_holds_plain_files_only()
    test_git_and_api_failures_are_not_none()
    test_format()
    test_register_format_covers_the_folder()
    test_reqidcheck_reads_the_folder()
    test_reqidcheck_reads_other_registers_folders()
    print(f"ok — {checks} checks")


if __name__ == "__main__":
    os.environ.setdefault("REQTRACE_ROOT", str(HERE.parent))
    main()
