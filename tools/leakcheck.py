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
the wording, the links and tailnet hosts are looked for, and it says so. Exit 0 clean, 1 a leak, 2 the private register could not be read.
"""
import argparse
import re
import subprocess
import sys
import tempfile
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


def words(text):
    return WORD.findall(text.lower())


def shingles(text):
    tokens = words(text)
    return {" ".join(tokens[i:i + SHINGLE]) for i in range(len(tokens) - SHINGLE + 1)}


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
        directory = Path(directory)
        if not (directory / "requirements.yml").is_file():
            raise FileNotFoundError(f"{directory}: no private register")
        entries = reqtrace.load_register(directory / "requirements.yml", _stack=[])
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


def register_files(root):
    root = Path(root)
    files = [root / "requirements.yml"] + sorted((root / "requirements").glob("*.md"))
    return [f for f in files if f.is_file()]


def scan_register_text(name, text, private):
    """Leak lines of one register file's text."""
    out = []
    flat = " ".join(words(text))
    for m in private.id_rx.finditer(text):
        out.append(f"{name}: names the private id {m.group(1)}")
    for title in private.titles:
        if title and title in flat:
            out.append(f"{name}: carries a private entry's title")
    for phrase in shingles(text) & private.phrases:
        out.append(f"{name}: carries a private entry's wording: \"{phrase}\"")
    for m in WORDING.finditer(text):
        out.append(f"{name}: business or licensing-strategy wording: \"{m.group(0)}\"")
    for rx in private.terms:
        if rx.search(text):
            out.append(f"{name}: names a private term ({rx.pattern[:24]}...)")
    for m in LINK.finditer(text):
        out.append(f"{name}: links private-requirements: \"{m.group(0)}\"")
    return out


def scan_code_text(name, text, private):
    """Leak lines of any tracked file: an `@req` marker to a private id, a link into the private register, a term no
    file may carry, a tailnet host. The line never repeats the name, so a public log does not either."""
    out = [f"{name}: @req marker to the private id {m.group(1)}" for m in private.marker_rx.finditer(text)]
    out += [f"{name}: links private-requirements" for _ in LINK.finditer(text)]
    out += [f"{name}: names a term no file may carry (leak-terms-code.txt)" for rx in private.code_terms if rx.search(text)]
    out += [f"{name}: names a tailnet host (*.ts.net); an example uses example.ts.net" for _ in TAILNET_HOST.finditer(text)]
    return out


def tracked_text(root):
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True)
    if listed.returncode:
        raise FileNotFoundError(f"git ls-files in {root}: {listed.stderr.strip()}")
    for rel in filter(None, listed.stdout.split("\0")):
        path = Path(root) / rel
        if path.is_file() and not path.is_symlink():
            try:
                yield rel, path.read_text()
            except (UnicodeDecodeError, OSError):
                continue


def scan_tree(root, private):
    out = []
    registers = {f.resolve() for f in register_files(root)}
    for rel, text in tracked_text(root):
        out += scan_code_text(rel, text, private)
        if (Path(root) / rel).resolve() in registers:
            out += scan_register_text(rel, text, private)
    return out


def scan_history(root, span, private):
    """Every line each commit in `span` adds, read as the file it lands in would be."""
    out = []
    commits = subprocess.run(["git", "-C", str(root), "rev-list", span], capture_output=True, text=True)
    if commits.returncode:
        raise FileNotFoundError(f"git rev-list {span}: {commits.stderr.strip()}")
    for sha in commits.stdout.split():
        patch = subprocess.run(["git", "-C", str(root), "show", "--format=", "-U0", "--no-renames", sha],
                               capture_output=True, text=True, errors="replace").stdout
        current, added = None, {}
        for line in patch.splitlines():
            if line.startswith("+++ "):
                current = line[6:] if line.startswith("+++ b/") else None
            elif line.startswith("+") and current:
                added.setdefault(current, []).append(line[1:])
        for path, lines in added.items():
            text = "\n".join(lines)
            out += [f"{sha[:10]} {x}" for x in scan_code_text(path, text, private)]
            if path == "requirements.yml" or (path.startswith("requirements/") and path.endswith(".md")):
                out += [f"{sha[:10]} {x}" for x in scan_register_text(path, text, private)]
    return out


def cmd_check(args):
    try:
        private = Private(args.private)
        found = scan_tree(args.root, private)
        if args.history:
            found += scan_history(args.root, args.history, private)
    except FileNotFoundError as error:
        print(f"leakcheck: could not read: {error}", file=sys.stderr)
        return 2
    for line in sorted(set(found)):
        print(f"leakcheck: {line}")
    if args.private is None:
        print("leakcheck: no private register given, so only business wording, links into it and tailnet hosts were looked for")
    clean = f"clean against {len(private.ids)} private ids, {len(private.phrases)} phrases, {len(private.terms) + len(private.code_terms)} terms"
    print("leakcheck: " + (f"{len(set(found))} leak(s)" if found else clean + (f", history {args.history}" if args.history else "")))
    return 1 if found else 0


def cmd_selftest(_args):
    """Plant a private id, a private sentence, a marker, a term and a host in a scratch repository and see each caught."""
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
        (private / "leak-terms-code.txt").write_text("# comment\nre:\\bquay-\\d+\\b\n")
        prose, net = "# PUB-1 - A public thing\n\n## need\n\nFine.\n", ".ts" + ".net"  # split: this file is checked too
        clean = "meta:\n  project: y\n\nrequirements:\n\n  - id: PUB-1\n    title: A public thing\n" \
                "    status: next\n    kind: constraint\n    projects: [y]\n    text: requirements/PUB-1.md\n"
        cases = [
            ("a clean register", clean, "# PUB-1 - A public thing\n\n## need\n\nNothing secret here.\n", None, False),
            ("a private id in the text", clean, "# PUB-1 - A public thing\n\n## need\n\nSee ZQX-9.\n", None, True),
            ("a private sentence", clean, f"# PUB-1 - A public thing\n\n## need\n\nAs said, {sentence}.\n", None, True),
            ("a private title", clean, "# PUB-1 - A public thing\n\n## need\n\nA ferry keeps its timetable away "
             "from every passenger list.\n", None, True),
            ("a private host", clean, "# PUB-1 - A public thing\n\n## need\n\nIt runs on harbour-7.internal.\n",
             None, True),
            ("a link into the private register", clean, "# PUB-1 - A public thing\n\n## need\n\nSee "
             "github.com/lumilang/private-requirements" + "/blob/main/requirements/ZQX-9.md.\n", None, True),
            ("business wording", clean, "# PUB-1 - A public thing\n\n## need\n\nIt grows revenue.\n", None, True),
            ("an @req marker in code", clean, "# PUB-1 - A public thing\n\n## need\n\nFine.\n",
             "/* @" + "req ZQX-9 */\nint x;\n", True),
            ("a term no file may carry, in code", clean, prose, "run_on(\"quay-12\");\n", True),
            ("a register term in code, where only the register is held to it", clean, prose,
             "a harbour-7.internal b\n", False),
            ("a tailnet host in code", clean, prose, f'"https://hub.tail12ab34{net}/x"\n', True),
            ("a tailnet host with a port", clean, prose, f"wss://hub.big-cat{net}:8443\n", True),
            ("a tailnet under a wildcard", clean, prose, f"*.big-cat{net}\n", True),
            ("a tailnet host in the register", clean, prose + f"\nIt runs on hub.big-cat{net}.\n", None, True),
            ("an example host", clean, prose, f"https://example{net} https://cloud.example{net}/x\n", False),
            ("the bare suffix", clean, prose, f'("{net}",)  # *{net}\n', False),
            ("another domain's name", clean, prose, f"http://cloud{net}.example.com x{net}work\n", False),
        ]
        bad = 0
        import os
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
        pattern = Private(private)
        for what, register, prose, code, expect in cases:
            subprocess.run(["rm", "-rf", str(public)], check=True)
            (public / "requirements").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(public)], check=True)
            (public / "requirements.yml").write_text(register)
            (public / "requirements/PUB-1.md").write_text(prose)
            if code:
                (public / "main.c").write_text(code)
            subprocess.run(["git", "-C", str(public), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(public), "commit", "-qm", "x"], check=True, env=env)
            caught = bool(scan_tree(public, pattern))
            bad += caught != expect
            print(f"{'ok  ' if caught == expect else 'FAIL'} {what}: {'caught' if caught else 'clean'}")
        without = [bool(scan_register_text("r.md", text, Private(None))) for text in
                   ("It grows revenue.", "github.com/lumilang/private-requirements" + "/blob/main/x.md", "See ZQX-9.")]
        bad += without != [True, True, False]
        print(f"{'ok  ' if without == [True, True, False] else 'FAIL'} without a private register, wording and links alone are caught: {without}")
        host = bool(scan_code_text("x.py", f"https://hub.big-cat{net}", Private(None)))
        bad += not host
        print(f"{'ok  ' if host else 'FAIL'} without a private register, a tailnet host is caught: {host}")
        # history: a leak one commit adds and the next removes is still caught
        (public / "requirements/PUB-1.md").write_text("# PUB-1 - A public thing\n\n## need\n\nSee ZQX-9.\n")
        subprocess.run(["git", "-C", str(public), "commit", "-qam", "leak"], check=True, env=env)
        (public / "requirements/PUB-1.md").write_text("# PUB-1 - A public thing\n\n## need\n\nFine.\n")
        (public / "main.c").unlink()
        subprocess.run(["git", "-C", str(public), "commit", "-qam", "unleak"], check=True, env=env)
        tip, history = bool(scan_tree(public, pattern)), bool(scan_history(public, "HEAD~2..HEAD", pattern))
        bad += tip or not history
        print(f"{'ok  ' if not tip and history else 'FAIL'} a leak a later commit removed: tip "
              f"{'caught' if tip else 'clean'}, history {'caught' if history else 'clean'}")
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
