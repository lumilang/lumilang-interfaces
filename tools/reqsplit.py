#!/usr/bin/env python3
"""
reqsplit — move an entry's prose out of the register, and prove nothing moved.

`requirements.yml` is what every agent reads first, and three quarters of it
was `need`, `accepts` and `note` - the argument for an entry and its
contract, prose that matters only to whoever is working on that one entry.
REG-1 splits the file by what a reader is doing: the register keeps the
metadata and the title, enough to tell a requirement exists and roughly what
it is; each entry's argument and its acceptance criteria live in
`requirements/<ID>.md` beside the register file that holds the entry, linked
by `text:`. `reqtrace show <ID>` folds it back in.

This tool is the split, and it is meant to be run again rather than merged
around. Write a new entry's `need:`, `accepts:` and `note:` inline, as
always, and run `apply`: every inline `need`/`accepts`/`note` in the root
register and in every file it includes is moved into its prose file, the
entry gets a `text:` line, and an entry that already has one gets its file's
section replaced by the inline text (which is what a branch written before
the split looks like after a rebase). Running it on a register with nothing
inline changes nothing. The prose file's `# <ID> — <title>` heading is
re-synced from the register's `title` on every run, so a title edit is one
edit.

Nothing is written unless the register the tool would produce loads, through
`tools/reqtrace.py`'s own reader, to the same requirements in the same order
with the same value in every field as the one it read. The single accepted
difference is a `need`/`note` line that begins with `#`: the inline reader
dropped those as comments, the prose reader keeps them, and the tool names
each one it restores. Any other difference refuses the write and says which
entry and which field.

Commands:
    apply [--dry-run]   split; --dry-run proves and reports, writes nothing
    verify <old.yml>    prove a monolithic register - `git show main:requirements.yml`,
                        say - loads to the same requirements as the tree now
    0 equivalent (and written, unless --dry-run), 1 not equivalent or a
    prose file could not be parsed, 2 the register could not be read

@req REG-1
"""
import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_format  # noqa: E402
import reqtrace  # noqa: E402

PROSE_DIR = "requirements"
SECTIONS = reqtrace.PROSE_SECTIONS
DASH = "—"


# --- reading one register file as text ------------------------------------

def register_files(root):
    """The root and every file it includes, depth first, each once."""
    out, seen = [], set()

    def walk(p):
        k = p.resolve()
        if k in seen or not p.is_file():
            return
        seen.add(k)
        out.append(p)
        _reqs, includes, _o = reqtrace.parse_entries(p.read_text())
        for c in includes:
            walk(p.parent / c)

    walk(Path(root))
    return out


def entry_spans(lines):
    """[(id, start, end)] - end exclusive. An entry runs to the next
    `  - id:`, the next column-zero key, or the end of the file."""
    starts = [(i, l.split(":", 1)[1].strip()) for i, l in enumerate(lines)
              if l.startswith("  - id:")]
    out = []
    for n, (i, rid) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        for j in range(i + 1, end):
            if lines[j] and not lines[j][0].isspace():
                end = j
                break
        out.append((rid, i, end))
    return out


def block_end(lines, i, end):
    """Exclusive end of the block scalar keyed at line i: following lines
    while blank or indented deeper than the key, trailing blanks given
    back so the entry's spacing survives."""
    j = i + 1
    while j < end and (not lines[j].strip()
                       or len(lines[j]) - len(lines[j].lstrip()) > 4):
        j += 1
    while j > i + 1 and not lines[j - 1].strip():
        j -= 1
    return j


def dedent(block):
    """Content lines of a block, with the common indent removed and blank
    lines kept: a blank line is a paragraph to a person."""
    ind = min((len(l) - len(l.lstrip()) for l in block if l.strip()),
              default=0)
    return [l[ind:] if l.strip() else "" for l in block]


def folded(lines):
    """What the register reader makes of these lines: stripped, non-blank,
    joined with single spaces."""
    return " ".join(x.strip() for x in lines if x.strip()).strip()


def legacy_folded(lines):
    """The same, minus lines starting with `#`, which the inline reader
    took for comments."""
    return folded(l for l in lines if not l.strip().startswith("#"))


# --- the prose file -------------------------------------------------------

def render_md(rid, title, sections):
    out = [f"# {rid} {DASH} {title}".rstrip(), ""]
    for s in SECTIONS:
        if s in sections:
            body = list(sections[s])
            while body and not body[-1].strip():
                body.pop()
            while body and not body[0].strip():
                body.pop(0)
            out += [f"## {s}", ""] + body + [""]
    return "\n".join(out).rstrip("\n") + "\n"


def without_blanks(text):
    """A prose file's lines minus blank ones: how hand and trim edits space
    sections is theirs, so only content differing earns a rewrite."""
    return [line for line in text.splitlines() if line.strip()]


def parse_md(text, path):
    """A prose file -> (heading line, {section: [raw lines]}), for merging.

    `reqtrace.split_sections` does the reading, the refusing (content with
    no heading, or a heading repeated in the file, raises rather than being
    dropped or overwritten silently - the failure this whole tool's
    self-check exists to catch), and the error's file context; `path` names
    the file every caller here already has in hand."""
    return reqtrace.split_sections(text, path)


# --- the split of one file ------------------------------------------------

def accepts_body(path, rid, parsed_by_id):
    """The accepts: section's body lines ("- item" per criterion), or raises
    reqtrace.ProseError if the register's accepts: is a block scalar instead
    of a list. reqtrace.accepts_shape is the one place that check lives,
    shared with load_register's FAULTS and cmd_show's print guard - this is
    just where split_file's own accepts handling calls it, pulled out since
    it is the one branch here with real internal branching of its own."""
    raw_accepts = parsed_by_id.get(rid, {}).get("accepts", [])
    fault = reqtrace.accepts_shape(raw_accepts)
    if fault:
        raise reqtrace.ProseError(f"{reqtrace.rel(path)}: {rid} {fault}")
    return [f"- {item}" for item in raw_accepts]


def split_file(path, text, existing):
    """One register file -> (new text, {prose path: md text}, notes).

    `existing` maps a prose path to its current text, so an entry that is
    already split merges rather than overwrites. Notes are human lines
    about what was done."""
    lines = text.splitlines()
    prose = {}
    notes = []
    edits = []                      # (start, end, replacement lines)
    # `accepts`/`title` are read through parse_entries, which folds a
    # wrapped one the way real YAML does - not this loop's own match, first line only.
    parsed_by_id = {r["id"]: r for r in reqtrace.parse_entries(text)[0]}
    for rid, s, e in entry_spans(lines):
        title, text_line, inline = "", None, {}
        i = s + 1
        while i < e:
            m = re.match(r"    (\w+):\s*(.*)$", lines[i])
            if not m:
                i += 1
                continue
            k, v = m.group(1), m.group(2).strip()
            if k == "title":
                title = parsed_by_id.get(rid, {}).get("title", v)
            elif k == "text":
                text_line = i
            elif k in SECTIONS:
                if k == "accepts":
                    j = block_end(lines, i, e)
                    body = accepts_body(path, rid, parsed_by_id)
                else:
                    j = block_end(lines, i, e) if v in (">", "|", ">-", "|-") \
                        else i + 1
                    body = dedent(lines[i + 1:j]) if j > i + 1 else [v]
                inline[k] = (i, j, body)
                i = j
                continue
            i += 1
        target = path.parent / PROSE_DIR / f"{rid}.md"
        if text_line is not None:
            named = re.match(r"    text:\s*(.*)$", lines[text_line]).group(1)
            target = path.parent / named.strip()
        if not inline and text_line is None:
            continue
        old = existing.get(target.resolve())
        heading, sections = parse_md(old, target) if old else ("", {})
        for k, (_i, _j, body) in inline.items():
            if k in sections:
                notes.append(f"{rid:<8} {k}: inline text replaces the "
                             f"section in {reqtrace.rel(target)}")
            sections[k] = body
        md = render_md(rid, title, sections)
        if without_blanks(md) != without_blanks(old or ""):
            prose[target] = md
            if old and not inline:
                notes.append(f"{rid:<8} heading re-synced in "
                             f"{reqtrace.rel(target)}")
        # Replace the first inline block with the link, drop the others.
        first = True
        for k in SECTIONS:
            if k not in inline:
                continue
            i, j, _body = inline[k]
            link = ([f"    text: {PROSE_DIR}/{rid}.md"]
                    if first and text_line is None else [])
            edits.append((i, j, link))
            first = False
    for i, j, repl in sorted(edits, reverse=True):
        lines[i:j] = repl
    return register_format.normalise("\n".join(lines) + ("\n" if text.endswith("\n") else "")), prose, notes


# --- the proof ------------------------------------------------------------

def inline_view(files):
    """The register as the inline reader sees it today: every entry from
    every file, prose from the entry where it is inline and from the prose
    file where it is not. This is the `before` of the equivalence check."""
    out = []
    for p in files:
        reqs, _inc, _o = reqtrace.parse_entries(p.read_text())
        for r in reqs:
            t = r.get("text")
            if isinstance(t, str) and t and (p.parent / t).is_file():
                _rid, _title, secs = reqtrace.read_prose(p.parent / t)
                for k, v in secs.items():
                    r.setdefault(k, v)
            out.append(r)
    return out


def compare(before, after, raw_of, allow_added=False):
    """(problems, restored). `raw_of(id, section)` gives the prose file's
    raw lines for an entry after the split, or None. `allow_added` is for
    `verify`, where the tree may carry entries written since the old file;
    `apply` reads and writes the same files, so there an id from nowhere is
    a parser disagreement and refused."""
    problems, restored = [], []
    b_ids, a_ids = [r["id"] for r in before], [r["id"] for r in after]
    missing = [i for i in b_ids if i not in a_ids]
    added = [i for i in a_ids if i not in b_ids]
    if missing:
        problems.append(f"{len(missing)} requirement(s) lost: "
                        f"{', '.join(missing)}")
    if added and not allow_added:
        problems.append(f"{len(added)} requirement(s) appeared from nowhere: "
                        f"{', '.join(added)}")
    elif added:
        restored.append(f"{len(added)} requirement(s) not in the old file, "
                        f"compared with nothing: {', '.join(added)}")
    # A normalised register is id-sorted, so the file's order carries no meaning.
    by_id = lambda requirement: register_format.natural_key(requirement["id"])
    common_before = sorted((x for x in before if x["id"] in set(a_ids)), key=by_id)
    common_after = sorted((x for x in after if x["id"] in set(b_ids)), key=by_id)
    for requirement_before, requirement_after in zip(common_before, common_after):
        requirement_id = requirement_before["id"]
        keys_before, keys_after = set(requirement_before) - {"text"}, set(requirement_after) - {"text"}
        if keys_before != keys_after:
            problems.append(f"{requirement_id:<8} fields differ: "
                            f"lost {sorted(keys_before - keys_after)}, gained {sorted(keys_after - keys_before)}")
            continue
        for field in sorted(keys_before):
            if requirement_before[field] == requirement_after[field]:
                continue
            raw = raw_of(requirement_id, field) if field in SECTIONS else None
            if (raw is not None and requirement_before[field] == legacy_folded(raw)
                    and requirement_after[field] == folded(raw)):
                restored.append(f"{requirement_id:<8} {field}: a line beginning with `#` "
                                f"the inline reader had dropped is back")
                continue
            problems.append(f"{requirement_id:<8} {field}: value differs\n"
                            f"           before: {str(requirement_before[field])[:70]}\n"
                            f"           after:  {str(requirement_after[field])[:70]}")
    return problems, restored


def staged_tree(files, staged):
    """Write the register files and their prose directories - current
    contents overlaid with `staged` - into a temp dir, mirroring their
    layout, so the result can be loaded without touching the tree."""
    tmp = Path(tempfile.mkdtemp(prefix="reqsplit-"))

    def at(p):
        # The absolute path, re-rooted under tmp, so relative links between
        # register files and prose files resolve exactly as they will in the
        # tree - wherever that tree is.
        return tmp.joinpath(*Path(p).resolve().parts[1:])

    for p in files:
        at(p).parent.mkdir(parents=True, exist_ok=True)
        at(p).write_text(p.read_text())
        d = p.parent / PROSE_DIR
        if d.is_dir():
            for f in d.glob("*.md"):
                at(f).parent.mkdir(parents=True, exist_ok=True)
                at(f).write_text(f.read_text())
    for p, text in staged.items():
        at(p).parent.mkdir(parents=True, exist_ok=True)
        at(p).write_text(text)
    return tmp, at


def prove(files, staged, root):
    """Load before and after, compare, and say so. Returns (ok, lines)."""
    before = inline_view(files)
    tmp, at = staged_tree(files, staged)
    try:
        after = reqtrace.load_register(at(Path(root)))
        faults = list(reqtrace.FAULTS)

        def raw_of(rid, k):
            r = next((x for x in after if x["id"] == rid), None)
            t = r.get("text") if r else None
            if not t:
                return None
            src = next((p for p in files
                        for e in reqtrace.parse_entries(p.read_text())[0]
                        if e["id"] == rid), None)
            f = at(src.parent / t) if src else None
            if not f or not f.is_file():
                return None
            _h, secs = parse_md(f.read_text(), f)
            return secs.get(k)

        problems, restored = compare(before, after, raw_of)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    lines = []
    if faults:
        lines.append("the result would not load cleanly:")
        lines += [f"  {f}" for f in faults]
    if problems:
        lines.append("the result is not the same register:")
        lines += [f"  {p}" for p in problems]
    for r in restored:
        lines.append(f"  restored  {r}")
    fields = sum(len(r) for r in before)
    lines.append(f"{len(before)} requirements before, {len(after)} after, "
                 f"{fields} field values compared"
                 + (", identical" if not problems and not restored else
                    f", identical but for {len(restored)} restored line(s)"
                    if not problems else ""))
    return not faults and not problems, lines


# --- commands -------------------------------------------------------------

def cmd_apply(a):
    root = Path(a.file).resolve()
    if not root.is_file():
        print(f"reqsplit: no register at {root}", file=sys.stderr)
        return 2
    files = register_files(root)
    existing = {}
    for p in files:
        d = p.parent / PROSE_DIR
        if d.is_dir():
            for f in d.glob("*.md"):
                existing[f.resolve()] = f.read_text()
    staged, notes, moved = {}, [], 0
    for p in files:
        text = p.read_text()
        new, prose, n = split_file(p, text, existing)
        notes += n
        if new != text:
            staged[p] = new
            moved += sum(1 for _ in re.finditer(r"(?m)^    (need|accepts|note):",
                                               text)) - \
                sum(1 for _ in re.finditer(r"(?m)^    (need|accepts|note):", new))
        staged.update(prose)
    if not staged:
        print(f"nothing to do: no inline need/accepts/note in {len(files)} "
              f"register file(s), every prose heading in sync")
        return 0
    ok, lines = prove(files, staged, root)
    for l in notes:
        print(f"  {l}")
    print("\n".join(lines))
    if not ok:
        print("\nreqsplit: refusing to write", file=sys.stderr)
        return 1
    if a.dry_run:
        print(f"\n--dry-run: would move {moved} block(s), write "
              f"{sum(1 for p in staged if p.suffix == '.md')} prose file(s) "
              f"and rewrite {sum(1 for p in staged if p.suffix != '.md')} "
              f"register file(s); nothing written")
        return 0
    for p, text in staged.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    print(f"\nmoved {moved} block(s) into "
          f"{sum(1 for p in staged if p.suffix == '.md')} prose file(s); "
          f"rewrote {sum(1 for p in staged if p.suffix != '.md')} register "
          f"file(s)")
    return 0


def cmd_verify(a):
    old = Path(a.old)
    if not old.is_file():
        print(f"reqsplit: no such file {old}", file=sys.stderr)
        return 2
    before, _inc, _o = reqtrace.parse_entries(old.read_text())
    after = reqtrace.load_register(a.file)
    faults = list(reqtrace.FAULTS)
    files = register_files(Path(a.file))

    def raw_of(rid, k):
        for p in files:
            for e in reqtrace.parse_entries(p.read_text())[0]:
                if e["id"] == rid and isinstance(e.get("text"), str):
                    f = p.parent / e["text"]
                    if f.is_file():
                        return parse_md(f.read_text(), f)[1].get(k)
        return None

    problems, restored = compare(before, after, raw_of, allow_added=True)
    for f in faults:
        print(f"  fault     {f}")
    for p in problems:
        print(f"  differs   {p}")
    for r in restored:
        print(f"  restored  {r}")
    fields = sum(len(r) for r in before)
    verdict = ("identical" if not problems and not restored
               else f"identical but for {len(restored)} restored line(s)"
               if not problems else f"{len(problems)} difference(s)")
    print(f"{len(before)} requirements in {old.name}, {len(after)} in the "
          f"tree, {fields} field values compared: {verdict}")
    return 1 if problems or faults else 0


def main():
    p = argparse.ArgumentParser(
        prog="reqsplit", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", default=str(reqtrace.REG),
                   help="the root register (default: requirements.yml)")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("apply",
                       help="move inline need/accepts/note into prose files")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_apply)
    s = sub.add_parser("verify", help="compare an old monolithic register "
                       "against the tree")
    s.add_argument("old")
    s.set_defaults(fn=cmd_verify)
    a = p.parse_args()
    try:
        sys.exit(a.fn(a) or 0)
    except register_format.FormatError as error:
        sys.exit(f"reqsplit: {error}")
    except reqtrace.ProseError as e:
        # A prose file's shape refused parse_md/split_sections outright -
        # the documented "1 ... or a prose file could not be parsed" exit,
        # now reachable instead of the tool reading it lossily and moving on.
        print(f"reqsplit: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
