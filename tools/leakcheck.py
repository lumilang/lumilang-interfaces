#!/usr/bin/env python3
"""leakcheck - nothing from the private register reaches a repository meant for release.

The patterns come from a checkout of private-requirements, read at run time so that no public file names them:
its ids, its entries' titles and every run of eight words in their need, accepts and note, the terms in its
`leak-terms.txt` (names of other products and of the private infrastructure: hosts, addresses, domains), plus
the business and licensing-strategy wording below. Its `leak-terms-code.txt`, when it has one, holds the terms that
no tracked file may carry, code and workflows included; `leak-terms.txt` is read against the register only.

    leakcheck.py check   [--private DIR] [--root DIR] [--history BASE..HEAD]
    leakcheck.py selftest

`check` reads this repository's register (requirements.yml, requirements/, lumilang-interfaces' own when it is
the checked root) for every pattern, and every tracked text file for an `@req` marker or a link that names a
private id or private-requirements' content, for a term of `leak-terms-code.txt` and for a host on somebody's
tailnet (an example uses example.ts.net). `--history` also reads the lines every commit in the range adds,
so a leak a later commit removed still fails. Without `--private`, as in a public repository's own workflow, only
the wording, the links and tailnet hosts are looked for, and it says so. Exit 0 clean, 1 a leak, 2 it could not be judged.

A public repository's log is public, so what this prints is the file, the line and the kind of rule: never the
text it found, a part of it or what stands around it, and nothing of an error either (@req REG-16).
"""
import argparse
import bisect
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import reqtrace

SHINGLE = 8
WORDING = re.compile(r"(?i)\b(revenue|affiliate|payouts?|monetis\w*|monetiz\w*|commercial licen[cs]e\w*|"
                     r"dual[- ]licens\w*|competitors?|market[- ](?:reach|share)|business model|unpaid path|"
                     r"pricing (?:model|tier|plan|page)s?|sell accounts|billing)\b")
# A link into the private register's content; cloning the repository to read the patterns is not one.
LINK = re.compile(r"(?i)private-requirements/(?:blob|tree|raw|commits?|requirements|lessons)/")
# A host on somebody's tailnet, by name. `example.ts.net`, the bare suffix and `*.ts.net` name none.
TAILNET_HOST = re.compile(r"(?i)(?<![\w-])(?!(?:[\w-]+\.)*example\.ts\.net)(?:[\w-]+\.)+ts\.net(?![\w-]|\.[a-z])")
WORD = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")


class Unreadable(Exception):
    """What could not be read, in words of this file: another error's own text may quote what it stumbled over."""


def words(text):
    return WORD.findall(text.lower())


def squashed(text):
    """The letters and digits alone, however a name joins its words."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def line_finder(text):
    """position -> its line number, without counting from the start each time."""
    breaks = [m.start() for m in re.finditer("\n", text)]
    return lambda position: bisect.bisect_left(breaks, position) + 1


def shingle_list(tokens):
    return [" ".join(tokens[i:i + SHINGLE]) for i in range(len(tokens) - SHINGLE + 1)]


def shingles(text):
    return set(shingle_list(words(text)))


def read_terms(path):
    """The patterns of one term file: `re:` lines as they are, the others as whole words; none without the file."""
    lines = [x.strip() for x in path.read_text().splitlines()] if path.is_file() else []
    return [re.compile(x[3:]) if x.startswith("re:") else re.compile(rf"(?i)(?<![\w-]){re.escape(x)}(?![\w-])")
            for x in lines if x and not x.startswith("#")]


class Private:
    """The patterns one private register yields; none without a directory."""

    def __init__(self, directory):
        self.ids, self.titles, self.phrases, self.terms = set(), set(), set(), []
        self.code_terms, self.names = [], set()
        self.id_rx = self.marker_rx = re.compile("(?!)")
        if directory is None:
            return
        directory = Path(directory)
        if not (directory / "requirements.yml").is_file():
            raise Unreadable("the private register: no requirements.yml in the directory given")
        entries = reqtrace.load_register(directory / "requirements.yml", _stack=[])
        if reqtrace.FAULTS or not entries:
            raise Unreadable("the private register: it has faults or no entry (`reqtrace.py check` there lists them)")
        self.ids = {e["id"] for e in entries}
        self.titles = {" ".join(words(e.get("title", ""))) for e in entries if len(words(e.get("title", ""))) >= 6}
        for e in entries:
            for part in ("need", "note"):
                self.phrases |= shingles(e.get(part) or "")
            for line in e.get("accepts") or []:
                self.phrases |= shingles(line)
        allow = directory / "leak-allow.txt"
        if allow.is_file():
            self.phrases -= {" ".join(words(x)) for x in allow.read_text().splitlines()
                             if x.strip() and not x.startswith("#")}
        self.terms = read_terms(directory / "leak-terms.txt")
        self.code_terms = read_terms(directory / "leak-terms-code.txt")
        literal = [x.strip() for name in ("leak-terms.txt", "leak-terms-code.txt") if (directory / name).is_file()
                   for x in (directory / name).read_text().splitlines() if not x.startswith(("re:", "#"))]
        self.names = {squashed(x) for x in [*self.ids, *self.titles, *literal]} - {""}
        ids = "|".join(sorted(map(re.escape, self.ids), key=len, reverse=True)) or "(?!)"
        self.id_rx = re.compile(rf"(?<![A-Za-z0-9-])({ids})(?![0-9])")
        self.marker_rx = re.compile(rf"@req\s+({ids})(?![0-9])")


def register_files(root):
    root = Path(root)
    files = [root / "requirements.yml"] + sorted((root / "requirements").glob("*.md"))
    return [f for f in files if f.is_file()]


def scan_register_text(text, private):
    """[(line, kind of rule)] of what one register file's text leaks."""
    line, lowered = line_finder(text), text.lower()
    lowered_line = line_finder(lowered)  # a few characters change their length in lower case

    def lines(rx):
        return [line(m.start()) for m in rx.finditer(text)]
    tokens = [(m.group(0), lowered_line(m.start())) for m in WORD.finditer(lowered)]
    flat = " ".join(token for token, _ in tokens)
    out = [(n, "names a private id") for n in lines(private.id_rx)]
    out += [(tokens[flat[:flat.index(title)].count(" ")][1], "carries a private entry's title")
            for title in private.titles if title in flat]
    out += [(tokens[i][1], "carries a private entry's wording")
            for i, phrase in enumerate(shingle_list([token for token, _ in tokens])) if phrase in private.phrases]
    out += [(n, "business or licensing-strategy wording") for n in lines(WORDING)]
    out += [(n, "names a private term (leak-terms.txt)") for rx in private.terms for n in lines(rx)]
    return out + [(n, "links private-requirements") for n in lines(LINK)]


def scan_code_text(text, private):
    """[(line, kind of rule)] of any tracked file: an `@req` marker to a private id, a link into the private register,
    a term no file may carry, a tailnet host."""
    rules = [(private.marker_rx, "@req marker to a private id"), (LINK, "links private-requirements"),
             (TAILNET_HOST, "names a tailnet host (*.ts.net); an example uses example.ts.net")]
    rules += [(rx, "names a term no file may carry (leak-terms-code.txt)") for rx in private.code_terms]
    line = line_finder(text)
    return [(line(m.start()), kind) for rx, kind in rules for m in rx.finditer(text)]


def printable(path, number, private):
    """`path`, or its number among the files read when the name itself may hold what must not be repeated. It withholds
    more than the check refuses: a name joins and spells words its own way, so terms are compared by their letters."""
    views = [path, re.sub(r"[^A-Za-z0-9.-]", " ", path), " ".join(words(re.sub(r"[\W_]+", " ", path)))]
    patterns = [private.id_rx, *private.terms, *private.code_terms, TAILNET_HOST, WORDING, LINK]
    held = any(re.search(rx.pattern, view, rx.flags | re.I) for rx in patterns for view in views)
    held = held or any(name in squashed(path) for name in private.names) or shingles(views[-1]) & private.phrases
    # A name git had to quote is spelled in escapes, which none of this reads.
    held = held or path.startswith('"')
    return f"file {number} (its name is withheld)" if held else "".join(c if c.isprintable() else "?" for c in path)


def git(root, *args):
    answer = subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=false", *args], capture_output=True)
    if answer.returncode:
        raise Unreadable(f"the checked repository: git {args[0]} failed")
    return os.fsdecode(answer.stdout)  # a name that is not UTF-8 still opens its file; not text=True, which makes a line of every carriage return


def tracked_text(root):
    """(number in `git ls-files`, path, text) of each tracked text file."""
    for number, rel in enumerate(filter(None, git(root, "ls-files", "-z").split("\0")), 1):
        path = Path(root) / rel
        if path.is_file() and not path.is_symlink():
            try:
                yield number, rel, path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            except OSError as error:
                raise Unreadable(f"file {number} of git ls-files") from error


def scan_tree(root, private):
    out = []
    registers = {f.resolve() for f in register_files(root)}
    for number, rel, text in tracked_text(root):
        found = scan_code_text(text, private)
        if (Path(root) / rel).resolve() in registers:
            found += scan_register_text(text, private)
        if found:
            name = printable(rel, number, private)
            out += [f"{name}:{line}: {kind}" for line, kind in found]
    return out


def added_lines(patch):
    """{path: [(line number in the commit's file, text)]} of a `git show -U0` patch, a merge's combined one too."""
    out, path, left, parents, at = {}, None, 0, 1, 0
    for line in patch.split("\n"):
        if left > 0:
            marks = line[:parents]
            if marks.startswith("\\") or "-" in marks:
                continue
            if "+" in marks and path:
                out.setdefault(path, []).append((at, line[parents:].removesuffix("\r")))
            at, left = at + 1, left - 1
        elif line.startswith("+++ "):
            name = line[4:].rstrip("\t")
            path = name[2:] if name.startswith("b/") else '"' + name[3:-1] if name.startswith('"b/') else None
        elif hunk := re.match(r"(@@+) .*?\+(\d+)(?:,(\d+))? @@", line):
            parents, at, left = len(hunk.group(1)) - 1, int(hunk.group(2)), int(hunk.group(3) or 1)
    return out


def scan_history(root, span, private):
    """Every line each commit in `span` adds, read as the file it lands in would be."""
    out = []
    for sha in git(root, "rev-list", span, "--").split():
        patch = git(root, "show", "--format=", "-U0", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color",
                    "--src-prefix=a/", "--dst-prefix=b/", sha)
        for number, (path, lines) in enumerate(added_lines(patch).items(), 1):
            text = "\n".join(line for _, line in lines)
            found = scan_code_text(text, private)
            if path == "requirements.yml" or (path.lstrip('"').startswith("requirements/") and path.endswith(".md")):
                found += scan_register_text(text, private)
            if found:
                name = printable(path, number, private)
                out += [f"{sha[:10]} {name}:{lines[line - 1][0]}: {kind}" for line, kind in found]
    return out


def cmd_check(args):
    """Judge, and print only sentences written in this file: a warning or an error of a library can quote a term."""
    try:
        with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            warnings.simplefilter("ignore")
            private = Private(args.private)
            found = scan_tree(args.root, private)
            if args.history:
                found += scan_history(args.root, args.history, private)
    except Unreadable as error:
        print(f"leakcheck: could not read {error}", file=sys.stderr)
        return 2
    except BaseException as error:  # its text and its traceback stay unsaid: this log may be public
        print(f"leakcheck: stopped by an error ({type(error).__name__}), its text is withheld; on your own machine "
              "`leakcheck.Private(DIR)` or `leakcheck.scan_tree(ROOT, ...)` in Python shows it", file=sys.stderr)
        return 2
    sys.stdout.reconfigure(errors="backslashreplace")  # an ASCII log takes every name
    for line in sorted(set(found)):
        print(f"leakcheck: {line}")
    if args.private is None:
        print("leakcheck: no private register given, so only business wording, links into it and tailnet hosts were looked for")
    clean = "clean" + (" against the private register" if args.private else "") + (f", history {args.history}" if args.history else "")
    print("leakcheck: " + (f"{len(set(found))} leak(s)" if found else clean))
    return 1 if found else 0


def cmd_selftest(_args):
    """Plant what must not be public in a scratch repository, and break the private register: each is caught, none repeated."""
    sentence = "the secret ferry schedule is known only to the harbour master and the night watch"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        private, public = tmp / "private", tmp / "public"
        for d in (private / "requirements", public / "requirements"):
            d.mkdir(parents=True)
        (private / "requirements.yml").write_text(
            "meta:\n  project: x\n\nrequirements:\n\n  - id: ZQX-9\n    title: A ferry keeps its timetable away "
            "from every passenger list\n    status: next\n    kind: constraint\n    projects: [x]\n"
            "    text: requirements/ZQX-9.md\n")
        (private / "requirements/ZQX-9.md").write_text(
            f"# ZQX-9 - A ferry keeps its timetable away from every passenger list\n\n## need\n\n{sentence}.\n\n"
            "## accepts\n\n- nobody else reads it\n")
        (private / "leak-terms.txt").write_text("harbour-7.internal\n")
        (private / "leak-terms-code.txt").write_text("# comment\nre:\\bquay-\\d+\\b\nre:(?m)^moor \\d+$\n")
        prose, net = "# PUB-1 - A public thing\n\n## need\n\nFine.\n", ".ts" + ".net"  # split: this file is checked too
        clean = "meta:\n  project: y\n\nrequirements:\n\n  - id: PUB-1\n    title: A public thing\n" \
                "    status: next\n    kind: constraint\n    projects: [y]\n    text: requirements/PUB-1.md\n"
        head, prose_at, code_at = "# PUB-1 - A public thing\n\n## need\n\n", "requirements/PUB-1.md:5: ", "main.c:2: "
        cases = [  # what, register prose, code, where it must be caught
            ("a clean register", head + "Nothing private here.\n", None, None),
            ("a private id in the text", head + "See ZQX-9.\n", None, prose_at),
            ("a private sentence", head + f"As said, {sentence}.\n", None, prose_at),
            ("a private title", head + "A ferry keeps its timetable away from every passenger list.\n", None, prose_at),
            ("a private host", head + "It runs on harbour-7.internal.\n", None, prose_at),
            ("a link into the private register", head + "See github.com/lumilang/private-requirements"
             "/blob/main/requirements/ZQX-9.md.\n", None, prose_at),
            ("business wording", head + "It grows revenue.\n", None, prose_at),
            ("an @req marker in code", prose, "\n/* @" + "req ZQX-9 */\nint x;\n", code_at),
            ("a term no file may carry, in code", prose, "\nrun_on(\"quay-12\");\n", code_at),
            ("a register term in code, where only the register is held to it", prose, "a harbour-7.internal b\n", None),
            ("a tailnet host in code", prose, f'\n"https://hub.tail12ab34{net}/x"\n', code_at),
            ("a tailnet host with a port", prose, f"\nwss://hub.big-cat{net}:8443\n", code_at),
            ("a tailnet under a wildcard", prose, f"\n*.big-cat{net}\n", code_at),
            ("a tailnet host in the register", head + f"It runs on hub.big-cat{net}.\n", None, prose_at),
            ("an example host", prose, f"https://example{net} https://cloud.example{net}/x\n", None),
            ("the bare suffix", prose, f'("{net}",)  # *{net}\n', None),
            ("another domain's name", prose, f"http://cloud{net}.example.com x{net}work\n", None),
        ]
        bad = 0
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")

        def commit(message):
            subprocess.run(["git", "-C", str(public), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(public), "commit", "-qm", message], check=True, env=env)

        def judge(what, code, places=(), extra=(), private=private):
            """Run the command as CI does: its exit code, every place it must name, and nothing of what it found."""
            nonlocal bad
            ran = subprocess.run([sys.executable, __file__, "check", "--private", str(private), "--root", str(public), *extra],
                                 capture_output=True, text=True)
            said = ran.stdout + ran.stderr
            repeated = re.search(r"(?i)zqx|ferry|passenger|\n::|harbour|quay|tail12|big-cat|revenue|traceback", said)
            fine = ran.returncode == code and all(place in said for place in places) and not repeated
            bad += not fine
            print(f"{'ok  ' if fine else 'FAIL'} {what}: exit {ran.returncode}" + (", and the output repeats it" if repeated else ""))

        for what, text, code, place in cases:
            subprocess.run(["rm", "-rf", str(public)], check=True)
            (public / "requirements").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(public)], check=True)
            (public / "requirements.yml").write_text(clean)
            (public / "requirements/PUB-1.md").write_text(text)
            if code:
                (public / "main.c").write_text(code)
            commit("x")
            judge(what, 1 if place else 0, [place] if place else [])
        without = [bool(scan_register_text(text, Private(None))) for text in
                   ("It grows revenue.", "github.com/lumilang/private-requirements" + "/blob/main/x.md", "See ZQX-9.")]
        bad += without != [True, True, False]
        print(f"{'ok  ' if without == [True, True, False] else 'FAIL'} without a private register, wording and links alone are caught: {without}")
        host = bool(scan_code_text(f"https://hub.big-cat{net}", Private(None)))
        bad += not host
        print(f"{'ok  ' if host else 'FAIL'} without a private register, a tailnet host is caught: {host}")
        # history: a leak one commit adds and the next removes is still caught, at the line that commit gave it
        (public / "requirements/PUB-1.md").write_text(head + "See ZQX-9.\n")
        (public / "main.c").write_text("int a;\nint b;\n++ b/none\nquay-12\r\n")
        (public / "quay-12.c").write_text("quay-12\n")
        commit("leak")
        judge("a file whose own name is private", 1, ["file 2 (its name is withheld):1: "])
        odd = ["my_quay-12_notes.c", "Quay-12.md", "zqx_9.txt", "requirements/harbour-7.internal_notes.md", f"hub.big-cat{net}_log.txt",
               "a-ferry-keeps-its-timetable-away-from-every-passenger-list.c", "\tquay-12.c", "\n::error::x.c", "requirements/revenue.md",
               os.fsdecode(b"\xff.c")]
        for name in odd:
            (public / name).write_text("quay-12\n")
        commit("odd names")
        judge("file names that spell it their own way", 1, ["leakcheck: 13 leak(s)"])
        judge("the same names, in the history", 1, ["leakcheck: 23 leak(s)"], ["--history", "HEAD~1..HEAD"])
        (public / "crlf.c").write_bytes(b"a\r\nmoor 5\r\nb\r\n")
        commit("line ends")
        for name in ("requirements/PUB-1.md", "crlf.c", "main.c", "quay-12.c", *odd):
            (public / name).unlink()
        (public / "requirements/PUB-1.md").write_text(prose)
        commit("unleak")
        judge("a leak a later commit removed, at the tip", 0)
        judge("a leak a later commit removed, in the history", 1, [prose_at, "main.c:4: ", "file 2 (its name is withheld):1: "],
              ["--history", "HEAD~4..HEAD"])
        judge("a whole-line term in a file with CRLF, in the history", 1, ["crlf.c:2: "], ["--history", "HEAD~2..HEAD"])
        judge("a range that does not exist", 2, extra=["--history", "ferry..HEAD"])
        judge("no private register", 2, private=tmp / "ferry")
        (private / "requirements/ZQX-9.md").rename(private / "kept.md")
        judge("a private entry without its text", 2)
        (private / "kept.md").rename(private / "requirements/ZQX-9.md")
        (private / "leak-terms.txt").write_text("re:harbour-(\n")
        judge("a term that is no pattern", 2)
        (private / "requirements.yml").write_text("requirements:\n  - id: ZQX-9\n    title: [the ferry\n")
        judge("a private register that does not parse", 2)
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(prog="leakcheck", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("check")
    run.add_argument("--private")
    run.add_argument("--root", default=str(reqtrace.ROOT))
    run.add_argument("--history")
    run.set_defaults(fn=cmd_check)
    sub.add_parser("selftest").set_defaults(fn=cmd_selftest)
    args = parser.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
