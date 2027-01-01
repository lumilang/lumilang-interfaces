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
tailnet (an example uses example.ts.net), the file's name included. A file of another encoding or a binary one is
read for the text it holds, and a host whose dots are escaped is read as the host. `--history` also reads the lines,
the file names and the message of every commit in the range, so a leak a later commit removed still fails. Without
`--private`, as in a public repository's own workflow, only the wording, the links and tailnet hosts are looked for,
and it says so. Exit 0 clean, 1 a leak, 2 it could not be judged.

A public repository's log is public, so what this prints is the file, the line and the kind of rule: never the
text it found, a part of it or what stands around it, and nothing of an error either.

@req REG-16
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

SHINGLE = 8
WORDING = re.compile(r"(?i)\b(revenue|affiliate|payouts?|monetis\w*|monetiz\w*|commercial licen[cs]e\w*|"
                     r"dual[- ]licens\w*|competitors?|market[- ](?:reach|share)|business model|unpaid path|"
                     r"pricing (?:model|tier|plan|page)s?|sell accounts|billing)\b")
# A link into the private register's content; cloning the repository to read the patterns is not one.
LINK = re.compile(r"(?i)private-requirements/(?:blob|tree|raw|commits?|requirements|lessons)/")
# A host on somebody's tailnet, by name. `example.ts.net`, the bare suffix and `*.ts.net` name none.
# The bounds keep a long dotted chain from taking a time that grows with its square; a match may start at any label.
TAILNET_HOST = re.compile(r"(?i)(?<![\w-])(?!(?:[\w-]{1,63}\.){0,7}example\.ts\.net)(?:[\w-]{1,63}\.){1,8}ts\.net(?![\w-]|\.[a-z])")
# What a text must hold before the slower pattern is worth trying: most of a binary file has neither.
NEEDS = {TAILNET_HOST: "ts.net", LINK: "private-requirements/"}
# One escaped character: \u002e, \x2e, %2e, &#46;, &#x2e;, a backslash before it (or several, as in a string's pattern), or a dot in brackets.
ESCAPE = re.compile(r"\\+u00([0-9a-fA-F]{2})|\\+x([0-9a-fA-F]{2})|%([0-9a-fA-F]{2})|&#x([0-9a-fA-F]{2});|&#(\d{2,3});|"
                    r"\\+([nrt])|\\+(\W)|\[(\.)\]")
WORD = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")


class Unreadable(Exception):
    """What could not be read, in words of this file: another error's own text may quote what it stumbled over."""


def words(text):
    return WORD.findall(text.lower())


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
        self.code_terms = []
        self.id_rx = self.marker_rx = re.compile("(?!)")
        if directory is None:
            return
        import reqtrace  # here, not above: it reads the repository's reqtrace.yml, and an error in that is withheld too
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
        ids = "|".join(sorted(map(re.escape, self.ids), key=len, reverse=True)) or "(?!)"
        self.id_rx = re.compile(rf"(?<![A-Za-z0-9-])({ids})(?![0-9])")
        self.marker_rx = re.compile(rf"@req\s+({ids})(?![0-9])")


def unescaped(text):
    """`text` with each escaped printable character as itself; an escaped line break or tab is a space, so lines stay lines."""
    def one(m):
        *hexes, decimal, blank, plain, dot = m.groups()
        code = next((int(x, 16) for x in hexes if x), int(decimal or 0))
        return " " if blank else plain or dot or (chr(code) if 32 <= code < 127 else m.group(0))
    return ESCAPE.sub(one, text)


def text_views(text):
    """The ways `text` can be read, line for line. Text of two bytes a character has a NUL in most of them; a binary file has
    them between its strings."""
    views = {text} if "\0" not in text else {text.replace("\0", "").replace("\r\n", "\n"), text.replace("\0", " ")}
    return views | {unescaped(view) for view in views}


def scan_register_text(text, private):
    """[(line, kind of rule)] of what one register file's text leaks."""
    return sorted({hit for view in text_views(text) for hit in scan_register_view(view, private)})


def scan_register_view(text, private):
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
    out = set()
    for view in text_views(text):
        line, low = line_finder(view), view.lower()
        out |= {(line(m.start()), kind) for rx, kind in rules if NEEDS.get(rx, "") in low for m in rx.finditer(view)}
    return sorted(out)


def is_register(path):
    return path == "requirements.yml" or (path.startswith("requirements/") and path.endswith((".md", ".yml")))


def name_views(path):
    """A file name as it is, without its extension, with every joint but `-` and `.` a space, and as words."""
    return [path, re.sub(r"\.\w+$", "", path), re.sub(r"[^A-Za-z0-9.-]", " ", path), " ".join(words(re.sub(r"[\W_]+", " ", path)))]


def name_has(patterns, path):
    return any(re.search(rx.pattern, view, rx.flags | re.I) for rx in patterns for view in name_views(path))


def name_leaks(path, private):
    """Whether no tracked file may have this name."""
    patterns = [TAILNET_HOST, *private.code_terms] + ([private.id_rx, *private.terms] if is_register(path) else [])
    return (name_has(patterns, path) or any(title.replace("-", " ") in name_views(path)[-1] for title in private.titles)
            or bool(shingles(name_views(path)[-1]) & private.phrases))


def printable(path, number, private, public):
    """`path` when the base already publishes that name, else its number: a new name can spell a term in ways no
    pattern foresees. One the patterns do find is withheld on the base too."""
    known = path in public and path.isprintable()
    held = known and (name_leaks(path, private) or name_has([private.id_rx, *private.terms, WORDING], path))
    return path if known and not held else f"file {number}"


def scan_file(path, number, text, private, public, line_of=lambda line: line):
    """Leak lines of one file's name and text."""
    kinds = ["its name holds what no file may carry"] if name_leaks(path, private) else []
    found = scan_code_text(text, private) + (scan_register_text(text, private) if is_register(path) else [])
    if not kinds and not found:
        return []
    name = printable(path, number, private, public)
    return [f"{name}: {kind}" for kind in kinds] + [f"{name}:{line_of(line)}: {kind}" for line, kind in found]


def git(root, *args):
    answer = subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=false", *args], capture_output=True)
    if answer.returncode:
        raise Unreadable(f"the checked repository: git {args[0]} failed")
    return os.fsdecode(answer.stdout)  # a name that is not UTF-8 still opens its file; not text=True, which makes a line of every carriage return


def paths(listing):
    return [name for name in listing.split("\0") if name]


def scan_tree(root, private, public=()):
    out = []
    for number, rel in enumerate(paths(git(root, "ls-files", "-z")), 1):
        path = Path(root) / rel
        try:
            text = os.readlink(path) if path.is_symlink() else os.fsdecode(path.read_bytes()) if path.is_file() else ""
        except OSError as error:
            raise Unreadable(f"file {number} of git ls-files") from error
        if "\0" not in text:
            text = text.replace("\r\n", "\n").replace("\r", "\n")
        out += scan_file(rel, number, text, private, public)
    return out


def unquoted(name):
    """A name as git prints it in a patch, quoted when it holds a quote, a backslash or a control character, as it is on disk."""
    if not name.startswith('"'):
        return name.rstrip("\t")
    plain = dict(zip('abtnvfr"\\', '\a\b\t\n\v\f\r"\\'))
    return re.sub(r'\\([0-7]{3}|.)', lambda m: plain.get(m.group(1)) or chr(int(m.group(1), 8)), name[1:-1])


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
            name = unquoted(line[4:])
            path = name[2:] if name.startswith("b/") else None
        elif hunk := re.match(r"(@@+) .*?\+(\d+)(?:,(\d+))? @@", line):
            parents, at, left = len(hunk.group(1)) - 1, int(hunk.group(2)), int(hunk.group(3) or 1)
    return out


def scan_history(root, span, private, public=()):
    """Every commit in `span`: its message, the names of its files and the lines it adds, read as the file they land in would be."""
    out = []
    for sha in git(root, "rev-list", span, "--").split():
        message = git(root, "show", "-s", "--format=%B", sha)
        found = [f"message:{line}: {kind}" for line, kind in scan_code_text(message, private)]
        added = added_lines(git(root, "show", "--format=", "-U0", "--text", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color",
                                "--src-prefix=a/", "--dst-prefix=b/", sha))
        listing = paths(git(root, "show", "--format=", "--name-only", "--no-renames", "-z", sha))
        kept = paths(git(root, "diff-tree", "-r", "-c", "--root", "--no-commit-id", "--name-only", "--no-renames", "--diff-filter=d", "-z", sha))
        for path in sorted({*kept, *added}):
            lines = added.get(path, [])
            found += scan_file(path, listing.index(path) + 1, "\n".join(line for _, line in lines), private, public, lambda line, lines=lines: lines[line - 1][0])
        out += [f"{sha[:10]} {x}" for x in found]
    return out


def cmd_check(args):
    """Judge, and print only sentences written in this file: a warning or an error of a library can quote a term."""
    try:
        with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            warnings.simplefilter("ignore")
            if args.root is None:
                import regroot
                args.root = str(regroot.ROOT)
            private = Private(args.private)
            base = args.history.split("..")[0] if ".." in (args.history or "") else None
            public = set(paths(git(args.root, "ls-tree", "-r", "-z", "--name-only", "--full-tree", base))) if base else ()
            found = scan_tree(args.root, private, public)
            if args.history:
                found += scan_history(args.root, args.history, private, public)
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
    if any(re.search(r"(^| )file \d+:", line) for line in found):
        print("leakcheck: a file the base does not have is given by its line in `git ls-files`, or in "
              "`git show --format= --name-only --no-renames COMMIT`")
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
            ("a tailnet host with its dots escaped for JSON", prose, "\n" + f"hub.big-cat{net}".replace(".", "\\u002e"), code_at),
            ("a tailnet host with its dots escaped for a pattern", prose, "\n" + f"hub.big-cat{net}".replace(".", "\\."), code_at),
            ("a tailnet host with its dots in brackets", prose, "\n" + f"hub.big-cat{net}".replace(".", "[.]"), code_at),
            *((f"a tailnet host with its dots as {dot}", prose, "\n" + f"hub.big-cat{net}".replace(".", dot), code_at)
              for dot in ("\\x2e", "%2e", "&#x2e;", "&#46;", "\\\\.", "\\\\u002e")),
            ("a term in Latin-1", prose, "\n\u00e4 quay-12\n".encode("latin-1"), code_at),
            ("a term after an escaped line break", prose, '\n"x\\nquay-12"', code_at),
            ("a term in UTF-16", prose, "\nrun_on(quay-12)\n".encode("utf-16"), code_at),
            ("a term in a binary file", prose, b"\n\xff\xfe\x00\x01A\x00quay-12\x00\x89", code_at),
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
                                 capture_output=True, text=True, env=dict(env, REQTRACE_ROOT=str(public)))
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
                (public / "main.c").write_bytes(code if isinstance(code, bytes) else code.encode())
            commit("x")
            judge(what, 1 if place else 0, [place] if place else [], ["--history", "HEAD..HEAD"])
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
        judge("a file the base has, whose own name is private", 1, ["file 2:1: ", "main.c:4: "], ["--history", "HEAD..HEAD"])
        judge("no base to know a public name by", 1, ["file 1:4: ", "file 2:1: ", "file 4:5: "])
        judge("a commit in place of a range is no base", 1, ["leakcheck: file 1:4: "], ["--history", "HEAD"])
        odd = ["my_quay-12_notes.c", "Quay12.md", "zqx_9.txt", "requirements/harbour-7.internal_notes.md", f"hub.big-cat{net}.crt",
               "ferry-timetable.c", "\tquay-12.c", "\n::error::x.c", "requirements/revenue.md", os.fsdecode(b"\xff.c")]
        for name in odd:
            (public / name).write_text("quay-12\n")
        commit("odd names")
        judge("new files, whatever their names", 1, ["leakcheck: 32 leak(s)"], ["--history", "HEAD~1..HEAD"])
        (public / "crlf.c").write_bytes(b"a\r\nmoor 5\r\nb\r\n")
        commit("line ends")
        for name in ("requirements/PUB-1.md", "crlf.c", "main.c", "quay-12.c", *odd):
            (public / name).unlink()
        (public / "requirements/PUB-1.md").write_text(prose)
        commit("unleak")
        judge("a leak a later commit removed, at the tip", 0)
        judge("a leak a later commit removed, in the history", 1, [prose_at, " main.c:4: ", " file 2:1: "],
              ["--history", "HEAD~4..HEAD"])
        judge("a whole-line term in a file with CRLF, in the history", 1, [" file 1:2: "], ["--history", "HEAD~2..HEAD"])
        (public / "requirements/PUB-1.md").write_bytes((head + "See ZQX-9.\n").encode("utf-16"))
        judge("a private id in a UTF-16 register file", 1, ["requirements/PUB-1.md:5: "], ["--history", "HEAD..HEAD"])
        (public / "requirements/PUB-1.md").write_text(prose)
        (public / "link").symlink_to("quay-12")
        names = ["my_quay-12_notes.c", "Quay-12.md", "requirements/zqx-9.md", f"hub.big-cat{net}.crt",
                 "a-ferry-keeps-its-timetable-away-from-every-passenger-list.c", "the_secret_ferry_schedule_is_known_only_to_the.c"]
        for name in names:
            (public / name).write_text("")
        commit("names alone")
        judge("private names of empty files and a link's target, on the base", 1, ["leakcheck: 7 leak(s)"], ["--history", "HEAD..HEAD"])
        judge("the same in the history", 1, ["leakcheck: 14 leak(s)"], ["--history", "HEAD~1..HEAD"])
        for name in ["link", *names]:
            (public / name).unlink()
        commit("gone")
        (public / "quay-12.bin").write_bytes(b"\x00\x01")
        commit("Move\n\nto quay-12")
        judge("a binary file's private name", 1, ["file 1: its name"])
        (public / "quay-12.bin").unlink()
        (public / "main.c").write_bytes("a\nquay-12\n".encode("utf-16"))
        commit("fine")
        (public / "main.c").write_bytes(b"int a;\n")
        commit("fine")
        judge("a commit's message, a name and UTF-16 text, at the tip", 0)
        judge("a commit's message, a name and UTF-16 text, in the history", 1,
              [" message:3: ", " file 1: its name", " file 1:2: "], ["--history", "HEAD~3..HEAD"])
        judge("a range that does not exist", 2, extra=["--history", "ferry..HEAD"])
        judge("no private register", 2, private=tmp / "ferry")
        (private / "ferry.txt").write_text("ferry: [quay-12\n")
        (public / "reqtrace.yml").symlink_to(private / "ferry.txt")
        judge("a reqtrace.yml linked to a private file", 2)
        (public / "reqtrace.yml").unlink()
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
    run.add_argument("--root")
    run.add_argument("--history")
    run.set_defaults(fn=cmd_check)
    sub.add_parser("selftest").set_defaults(fn=cmd_selftest)
    args = parser.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
