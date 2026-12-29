#!/usr/bin/env python3
"""
reqtrace — keep the code and the requirements pointing at each other.

The register (`requirements.yml`) is the source of truth for the shape of the
software. Code carries `@req <ID>` markers back to it:

    /* @req ID */                     one function or declaration
    /* @req ID begin */ ... /* @req end */    an explicit region
    <!-- @req ID -->                  in Markdown, the only form counted there

Two directions matter, and the second is the one that is usually missing:

  forward   given a requirement, what does it demand?      -> show
  backward  given a requirement, what did it put here?     -> impact

`impact` is what makes a requirement retractable. When a constraint stops
being true, it names every region that exists only because of it, so the code
can shrink back instead of accreting.

This tree is several projects, not one, and a constraint binds some of them
and not others. `requirements.yml` names the projects once and every
requirement says which it binds, so "what is this project actually under?" is
a question with an answer instead of a reading exercise.

The register is one file to read and several to open (REG-1).
`requirements.yml` carries each entry's metadata and title; the entry's
`need`, `accepts` and `note` live in the markdown file its `text:` names,
`requirements/<ID>.md`, which `show` renders inline. A register file may
`include:` child register files, so a project's requirements can sit beside
its code; an incident that produced a requirement is a lesson in `lessons/`,
naming the entry in its header, and `show` lists them. `tools/reqsplit.py`
performs the split and refuses unless the result reads back identically.

Commands:
    check            every requirement traced, every marker resolvable,
                     every reference between requirements resolvable, every
                     requirement naming projects that exist, and obsolete
                     requirements reported with what still uses them, and
                     `done` requirements traced into a source no lab
                     compiles listed when they carry no `glass:` evidence;
                     open hypotheses listed; and the register's own
                     structure: an include that cycles or is missing, a
                     `text:` that does not resolve, a prose file nothing
                     links or whose heading names another entry, a lesson
                     naming a requirement that does not exist
    show   <ID>      one requirement with its prose, its lessons and its
                     code regions
    impact <ID>      what to revisit if this requirement is retired
    cost             measured penalties, per requirement
    map              the whole matrix
    projects         the projects, and where they couple
    project <name>   one project's whole constraint set
    driver <name>    one driver, and every requirement serving it
    revisit [phase]  decisions taken under an assumption that expires
    release-check <phase>
                     stand in front of a release and be told what must be
                     resolved first. 0 nothing blocks, 1 something does,
                     2 the question could not be asked
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import yaml

import register_format
import regroot

# The checked repository and its own register; the shared register beside these tools is read with it (regroot).
ROOT = regroot.ROOT
REG = ROOT / "requirements.yml"
REPOSITORY = regroot.REPOSITORY
SHARED_REG = regroot.SHARED / "requirements.yml" if regroot.SHARED else None
# The shared register itself: its entries are interfaces, and only those naming it must trace into its tools.
IS_SHARED = regroot.SHARED is None
# A repository whose register holds requirements whose code lives elsewhere (`code: false`) traces nothing itself.
TRACES_CODE = regroot.CONFIG.get("code", True)
SCAN_DIRS = list(regroot.CONFIG.get("scan") or [])
# Directories holding another repository's pinned copy (`vendored:`): their markers belong to that repository's
# register, so this one neither scans them nor reports them as stray.
VENDORED = tuple(d.rstrip("/") + "/" for d in regroot.CONFIG.get("vendored") or [])
# Each root and extension holds code, not prose about it (a hook, skill, manifest, benchmark
# record, lumilang_*.inc, sdkconfig fragment): a marker outside the scan reads as traced and counts nothing.
# In .md only an HTML comment is a marker (MD_MARKER); prose there names ids freely (#436).
SCAN_EXT = {".c", ".h", ".inc", ".py", ".sh", ".yml", ".js", ".mjs", ".ts", ".tsx",
            ".csv", ".md", ".jsx", ".cjs", ".cmake"}
# Names whose suffix is a variant, not a type: sdkconfig.defaults.esp32s3, Dockerfile.lab.
SCAN_STEMS = {"sdkconfig", "CMakeLists", "Dockerfile"}
# Sources no lab compiles. panel/main/CMakeLists.txt swaps panel_display.c and panel_input.c out
# under PANEL_SIM, so the only tier that runs it is a board. A `done` traced
# here with no `glass:` line has been read and built and not observed; `check`
# lists those rather than failing, because nothing in CI can yet produce the
# evidence that would clear them. An entry may name a file or a directory;
# matching is by path segment (see hardware_only()).
HARDWARE_ONLY = tuple(regroot.CONFIG.get("hardware_only") or ())


def hardware_only(p):
    """Is this traced path one no lab compiles?

    Compared segment by segment against HARDWARE_ONLY rather than as text:
    the paths come from `Path.relative_to(ROOT)`, whose str() carries the
    running platform's separator, and an entry naming a directory should
    cover what is under it."""
    parts = Path(p).parts
    return any(parts[:len(e)] == e
               for e in (tuple(Path(h).parts) for h in HARDWARE_ONLY))


def scannable(f):
    """A file the trace opens: a known source extension, or an extensionless
    file that starts with a shebang.

    The second half is for programs whose name IS their command name: a shell
    program on PATH as `tool` is not called tool.sh so a suffix test notices
    it, and on the extension rule alone its markers were opened by nothing."""
    if "node_modules" in f.parts or not f.is_file():
        return False      # an installed package's text is not this tree's code
    if f.name.partition(".")[0] in SCAN_STEMS:
        return True
    if f.suffix:
        return f.suffix in SCAN_EXT
    try:
        with f.open("rb") as fh:
            return fh.read(2) == b"#!"
    except OSError:
        return False

# The vocabulary requirements.yml documents in its header. A status outside
# this set is a typo, and a typo silently exempts a requirement from checking.
STATUSES = ("done", "next", "open", "gap", "parked", "obsolete")

# Same argument as STATUSES: a kind outside this set is a typo, and two of
# them had drifted into being statuses in disguise (`kind: parked`).
KINDS = ("constraint", "capability", "budget")

# The phases a `provisional` entry may name, and the ladder `meta.stage` moves
# along. Deliberately two: a phase vocabulary long enough to argue about is a
# phase vocabulary nobody fills in the same way twice.
PHASES = ("proof of concept", "production")

# `provisional` is a mapping and this is all of it. `revisit` is required and
# at least one trigger must be present, because an entry naming no trigger is
# a decision that has been marked and still forgotten - which is the failure
# this field exists to prevent, so it must not be spellable.
PROVISIONAL_KEYS = ("phase", "when", "release", "overrides", "revisit")
PROVISIONAL_TRIGGERS = ("phase", "when")

# What a provisional decision does to a release, said by whoever wrote the
# entry rather than worked out by the tool. Not everything provisional stops a
# product going out: trading away rollback on a 4 MB board is a decision
# somebody has to re-affirm, and a deliberately plaintext transport reaching a
# stranger's wall is a different order of thing. Required, and with no default,
# because a default is the tool inferring the judgement it was told not to.
RELEASES = ("blocks", "reconsider")

# `projects: all` binds every project in the registry. Written out rather than
# implied by an empty field, because binding everything is a claim.
ALL = "all"

# One marker may chain ids (`@req A @req B */`); each id traces.
MARK_ONE = re.compile(r"((?:@req\s+[A-Z]+-?\d*\s*)+)(?:\*/|-->|$|#)")
MARK_ID = re.compile(r"@req\s+([A-Z]+-?\d*)")
MD_MARKER = re.compile(r"<!--\s*@req\b")
MARK_BEGIN = re.compile(r"@req\s+([A-Z]+-?\d*)\s+begin")
MARK_END = re.compile(r"@req\s+end")


# --- PyYAML. Hand-rolled until 2026-09-09: requirements.yml was not actually
# --- valid YAML then (a bare colon inside a `>` block anyone else's parser
# --- would choke on), and the tinylab this runs in daily had no PyYAML on its
# --- default `python3` either. Both are fixed now - the register is real
# --- YAML (2026-09-09) and k8s/esp32-lab/
# --- tiny-template.yml installs pyyaml into the shared pylib the same way it
# --- already installed jsonschema - so this is no longer the stated
# --- hand-rolling exception CLAUDE.md's "Tools are your friend" names;
# --- plugc.py's docstring is a separate, still-standing case.
#
# @req REG-1
# The register is several files, not one, and the reader is where that shows.
# A register file carries entries whose `need` and `note` live in the markdown
# file its `text:` names, and may `include:` child register files; the loader
# folds all of it back into the flat list of dicts every command has always
# read, so nothing downstream knows the file was ever split. What the loader
# cannot resolve - an include that cycles or is missing, a `text:` that does
# not exist, a prose file whose heading names another entry or whose shape
# would lose content (`split_sections`) - goes to FAULTS, and `check` reports
# it; a reader that silently dropped an entry, or part of one, would be the
# one failure this file exists to make impossible.

# The sections a prose file may carry, in the order `reqsplit` writes them.
# `accepts` is read differently from the other two (see read_accepts_lines):
# a list of criteria, not a folded paragraph, because that is its shape in
# the register and folding it would lose the boundary between one accept
# line and the next.
PROSE_SECTIONS = ("need", "accepts", "note")
LESSONS = ROOT / "lessons"
LESSON_TEMPLATE = "TEMPLATE.md"

# requirements/CLAUDE.md is orientation for the directory, not an entry's
# argument - the same carve-out LESSON_TEMPLATE gives lessons/TEMPLATE.md,
# for the same reason: a real file with no `text:` link, by design, not an
# argument nobody can reach.
PROSE_EXEMPT_DOCS = ("CLAUDE.md", "FIELDS.md")

# Filled by load_register(): what could not be resolved, in words, and which
# file each entry came from. Module state rather than a return value so the
# one loader call in main() feeds every command the same way it always has.
FAULTS = []
ORIGIN = {}          # id -> (relative path, line)
LOADED = []
FOLDER_FILES = []  # the register files an `include:` folder brought in; held to the root's shape          # every register file read, root first, as Paths


def rel(p):
    """A path as the register writes it - relative to the tree, posix."""
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(p).as_posix()


# libyaml reads the 7,000-line register in a third of the time; a PyYAML built without it falls back.
_BaseLoader = getattr(yaml, "CBaseLoader", yaml.BaseLoader)


class _RegisterLoader(_BaseLoader):
    """Reads a register file exactly as the hand-rolled reader always did:
    every field a string, unless it is itself a list or a mapping.
    `yaml.SafeLoader` would resolve a bare `2026-09-03` to a `date`, a bare
    `yes`/`no` to a `bool` and a bare `90912` to an `int`; `BaseLoader` runs
    no implicit-type resolution at all, so every untagged scalar comes back
    `str` - the one behaviour every caller of parse_entries already assumes,
    and the built-in loader for it rather than a hand-cleared resolver table.

    `add_constructor` on the mapping tag additionally stamps the 1-indexed
    source line of every mapping that carries an `id` onto `self.req_lines`
    - `safe_load()` does not expose node positions on its own, and REG-1's
    error messages point at a file and a line. `req_lines` is set here,
    not by each caller after construction, so `load_block()` can also
    build one of these directly - it never reads `id:` fields, so the
    dict just stays empty for it."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.req_lines = {}


def _construct_mapping_with_line(loader, node, deep=False):
    mapping = _BaseLoader.construct_mapping(loader, node, deep=deep)
    rid = mapping.get("id")
    if isinstance(rid, str):
        loader.req_lines.setdefault(rid, node.start_mark.line + 1)
    return mapping


_RegisterLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping_with_line)


def collapse_whitespace(value):
    """Every string leaf, `" ".join(value.split())` - the same flattening
    flush() always applied. A real YAML folded (`>`) scalar keeps one
    newline per blank line in the source and a quoted one keeps none; the
    hand-rolled reader never distinguished either case; it joined every
    line of a field with one space regardless. Re-flattening here, rather
    than teaching every caller PyYAML's own folding, keeps every field the
    single-spaced text callers and tests already compare against.

    Not underscore-prefixed: benchcheck.py and treecheck.py both need the
    identical walk over their own parsed YAML, and a third copy is what
    tools/copycheck.py (CI-10) exists to catch - so it is imported, the
    same way benchcheck.py already imports `load_register` from here."""
    if isinstance(value, str):
        return " ".join(value.split())
    if isinstance(value, list):
        return [collapse_whitespace(v) for v in value]
    if isinstance(value, dict):
        return {k: collapse_whitespace(v) for k, v in value.items()}
    return value


def parse_entries(text):
    """One register file's text -> (entries, includes, origins).

    A real YAML parser reads the file; requirements.yml's own shape does
    the rest. Entries are the `requirements:` list; `include:` is a
    top-level key PyYAML already resolves as a list of strings whichever
    way it is spelled, inline `[a, b]` or block `  - path`; everything else
    at column zero (`meta:`, `projects:`, `trees:`, `drivers:`) is left to
    load_block(), same as before.

    One line-for-line adjustment keeps this the same function callers have
    always had: every line whose first non-space character is `#` is
    blanked (not deleted, so origins still points at real file lines)
    before parsing. The hand-rolled reader always dropped such a line as a
    comment, including inside a `>` block - PLG-12's `need` lost a
    sentence to exactly that - and `reqsplit.py apply` still routes a
    freshly written inline `need`/`accepts`/`note` through this function
    before `read_prose` (which does not have this quirk) ever sees it, so
    test_split_and_prove pins the old behaviour rather than the correct
    one. Fixing it belongs with read_prose's own fix, not smuggled in here.
    """
    filtered = re.sub(r"(?m)^\s*#.*$", "", text)
    loader = _RegisterLoader(filtered)
    try:
        doc = loader.get_single_data() or {}
    finally:
        loader.dispose()
    reqs = collapse_whitespace(doc.get("requirements") or [])
    includes = doc.get("include") or []
    if isinstance(includes, str):
        includes = [includes]
    includes = collapse_whitespace(includes)
    return reqs, includes, loader.req_lines


class ProseError(Exception):
    """A prose file's shape does not match the fixed skeleton - content that
    `split_sections` would otherwise have to drop or overwrite to keep
    reading. Callers turn this into a FAULTS entry, the same as a missing
    `text:` file, so `check` reports it instead of the file going quietly
    thin (2026-09-07)."""


def split_sections(text, path=None):
    """A prose file's raw text -> (heading line, {section: [raw lines]}).

    The file is markdown with a fixed skeleton: `# <ID> — <title>` first,
    then one or more `## <word>` headings, each owning every line until the
    next one. Two shapes raise `ProseError` naming the line (and `path`,
    when given, the file), rather than being silently dropped or
    overwritten: content before the first heading that is not the title
    line, and a heading name repeated in the same file. Shared by
    `read_prose` (folds each section to one string) and `reqsplit.py`'s
    `parse_md` (keeps the raw lines to merge), so the strictness - and the
    error's file context - lives in one place for both readers."""
    heading, cur, out = "", None, {}
    for n, raw in enumerate(text.splitlines(), 1):
        m = re.match(r"^## (\w+)\s*$", raw)
        if m:
            name = m.group(1)
            if name in out:
                raise ProseError(f"{rel(path) + ': ' if path else ''}"
                                  f"line {n}: `## {name}` repeated - only "
                                  f"the last would ever be read")
            cur, out[name] = name, []
            continue
        if cur is None:
            if raw.startswith("# ") and not heading:
                heading = raw
                continue
            if raw.strip():
                raise ProseError(f"{rel(path) + ': ' if path else ''}"
                                  f"line {n}: content before any `## "
                                  f"heading` - it would never be read: "
                                  f"{raw.strip()[:60]!r}")
            continue
        out[cur].append(raw)
    return heading, out


def read_accepts_lines(lines, path=None):
    """A `## accepts` section's raw lines -> a list of criteria.

    A `- ` line starts a criterion; a following non-blank line that does not
    start one is a wrap, folded into the criterion still open - the same
    shape a register `accepts:` item takes (parse_entries). Content before
    the first `- ` is refused rather than dropped, the same discipline
    split_sections already holds the rest of a prose file to."""
    out = []
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        m = re.match(r"^-\s+(.*)$", s)
        if m:
            out.append(m.group(1).strip())
        elif out:
            out[-1] = f"{out[-1]} {s}".strip()
        else:
            raise ProseError(f"{rel(path) + ': ' if path else ''}"
                              f"`## accepts` has content before its first "
                              f"`- ` item: {s[:60]!r}")
    return out


def read_prose(path):
    """A prose file -> (heading id, heading title, {section: text or list}).

    A `need`/`note` section's value is its non-blank lines stripped and
    joined with single spaces - exactly what the register reader makes of a
    `>` block - so a value reads the same whichever file it is in. A blank
    line is a paragraph to a person and nothing to the tool. A line starting
    with `#` inside a section is content: the inline reader dropped such
    lines as comments, and this reader does not, which is the one place the
    two deliberately differ (PLG-12's need had lost a sentence to it).
    `accepts` is read as a list instead, by read_accepts_lines."""
    heading, sections = split_sections(path.read_text(), path)
    rid, title = None, ""
    h = re.match(r"^# (\S+)(?:\s+[—-]+\s+(.*))?\s*$", heading)
    if h:
        rid, title = h.group(1), (h.group(2) or "").strip()
    out = {}
    for s, lines in sections.items():
        out[s] = (read_accepts_lines(lines, path) if s == "accepts" else
                   " ".join(x.strip() for x in lines if x.strip()).strip())
    return rid, title, out


def load_register(path=None, _stack=None):
    """The register as a list of dicts - the root file, every file it
    includes, and every entry's prose folded back in from its `text:` file.

    Includes are followed depth first, in order, so `map` and `project` list
    a child's entries where its `include:` line sits. A cycle is refused by
    name rather than by recursion depth, because the message is the point:
    the file that closes the loop is the one to fix.
    """
    path = Path(path or REG)
    top = _stack is None
    if top:
        FAULTS.clear()
        ORIGIN.clear()
        LOADED.clear()
        FOLDER_FILES.clear()
        _stack = []
    key = path.resolve()
    if key in _stack:
        loop = [rel(p) for p in _stack[_stack.index(key):]] + [rel(key)]
        FAULTS.append(f"include cycle: {' -> '.join(loop)}")
        return []
    if not path.is_file():
        FAULTS.append(f"{rel(path)}: no such register file")
        return []
    LOADED.append(path)
    reqs, includes, origins = parse_entries(path.read_text())
    for r in [r for r in reqs if not r.get("id")]:
        FAULTS.append(f"{rel(path)}: an entry without an id ({r.get('title', 'no title')})")
        reqs.remove(r)
    for r in reqs:
        first = ORIGIN.get(r["id"])
        if first and first[0] != rel(path):
            FAULTS.append(f"{r['id']:<8} also defined in {first[0]} and {rel(path)}")
        ORIGIN.setdefault(r["id"], (rel(path), origins[r["id"]]))
        fault = accepts_shape(r.get("accepts"))
        if fault:
            FAULTS.append(f"{r['id']:<8} {fault}")
        t = r.get("text")
        if not isinstance(t, str) or not t:
            continue
        f = path.parent / t
        if not f.is_file():
            FAULTS.append(f"{r['id']:<8} text: {t} — no such file "
                          f"(from {rel(path)})")
            continue
        try:
            rid, title, sections = read_prose(f)
        except (OSError, UnicodeDecodeError) as e:
            FAULTS.append(f"{r['id']:<8} text: {t} — unreadable ({e})")
            continue
        except ProseError as e:
            FAULTS.append(f"{r['id']:<8} text: {e}")
            continue
        if rid != r["id"]:
            FAULTS.append(f"{r['id']:<8} text: {t} — its heading names "
                          f"{rid or 'nothing'}, not {r['id']}")
        elif title != r.get("title", ""):
            FAULTS.append(f"{r['id']:<8} text: {t} — heading title differs "
                          f"from the register's; `reqsplit.py apply` "
                          f"re-syncs it")
        for s, v in sections.items():
            if s not in PROSE_SECTIONS:
                FAULTS.append(f"{r['id']:<8} text: {t} — section `## {s}` "
                              f"is not one of {', '.join(PROSE_SECTIONS)}")
                continue
            if s in r:
                FAULTS.append(f"{r['id']:<8} {s}: written inline and in "
                              f"{t} — the file wins; `reqsplit.py apply` "
                              f"moves the inline one")
            r[s] = v
    for child in includes:
        if str(child).endswith("/"):  # a folder: every *.yml in it, by name, each a register file
            folder = path.parent / child
            files = sorted(folder.glob("*.yml")) if folder.is_dir() else []
            if not folder.is_dir():
                FAULTS.append(f"{rel(folder)}/: no such folder (named by include: in {rel(path)})")
            elif not files:
                FAULTS.append(f"{rel(folder)}/: holds no .yml file (named by include: in {rel(path)})")
            for member in files:
                FOLDER_FILES.append(member)
                reqs += load_register(member, _stack + [key])
        else:
            reqs += load_register(path.parent / child, _stack + [key])
    return reqs


def load_all():
    """This repository's register and the pinned shared one, each shared entry marked `_shared`.

    An id both define is reported as a duplicate by `check`, because ids are unique across every LumiLang
    register (REG-3)."""
    reqs = load_register()
    if SHARED_REG:
        shared = load_register(SHARED_REG, _stack=[])
        for r in shared:
            r["_shared"] = True
        reqs += shared
    return reqs


def must_trace(r):
    """A done or gap entry this repository's code must carry a marker for: every own one, and a shared one
    whose `repositories:` names this repository (in the shared register itself, every entry is shared)."""
    if r.get("status") not in ("done", "gap"):
        return False
    if r.get("_shared") or IS_SHARED:
        return REPOSITORY in (r.get("repositories") or [])
    return TRACES_CODE


def repository_faults(reqs):
    """`repositories:` belongs to shared entries only, and names repositories the shared register lists."""
    known = set(load_block("repositories"))
    out = []
    for r in reqs:
        names = r.get("repositories")
        shared = r.get("_shared") or IS_SHARED
        if names is not None and not shared:
            out.append(f"{r['id']:<8} repositories: only a lumilang-interfaces entry names the repositories keeping it")
        if shared and names is None:
            out.append(f"{r['id']:<8} repositories: missing - a shared entry names the repositories that keep it")
        for name in names if isinstance(names, list) else ([names] if names else []):
            if name not in known:
                out.append(f"{r['id']:<8} repositories: {name} - not in lumilang-interfaces' repositories block")
    return out


def linked_prose():
    """Every prose file an entry links, resolved, so `check` can list the
    ones nothing links: a file with no entry is an argument nobody can
    reach, which is the failure the `text:` link is meant to make visible."""
    out = set()
    for p in LOADED:
        for r, _inc, _o in [parse_entries(p.read_text())]:
            for e in r:
                t = e.get("text")
                if isinstance(t, str) and t:
                    out.add((p.parent / t).resolve())
    return out


def orphan_prose():
    """`requirements/*.md` beside a loaded register file that no entry in
    any loaded file links."""
    linked = linked_prose()
    out = []
    for p in LOADED:
        d = p.parent / "requirements"
        if d.is_dir():
            out += [rel(f) for f in sorted(d.glob("*.md"))
                    if f.resolve() not in linked
                    and f.name not in PROSE_EXEMPT_DOCS]
    return out


def load_lessons():
    """`lessons/*.md` -> [(relative path, {title, requirements, ...})].

    A lesson is an incident record: what happened, and which requirements it
    produced or changed. The file is markdown with a header block - `# title`
    first, then `key: value` lines up to the first blank line - and the one
    key the tool reads is `requirements`, a list of ids, which is the link
    from the record to the register. The register does not link back: one
    side owning the relation is what keeps it from drifting, and `show` reads
    it in the other direction. TEMPLATE.md is the shape, not a record."""
    out = []
    if not LESSONS.is_dir():
        return out
    for f in sorted(LESSONS.glob("*.md")):
        if f.name == LESSON_TEMPLATE:
            continue
        rec, header = {"title": "", "requirements": []}, False
        for raw in f.read_text().splitlines():
            if not rec["title"] and raw.startswith("# "):
                rec["title"] = raw[2:].strip()
                header = True
                continue
            if header and not raw.strip():
                if any(k != "title" for k in rec if rec[k]):
                    break           # the header block ends at its first gap
                continue
            m = re.match(r"^([a-z_]+):\s*(.*)$", raw)
            if header and m:
                k, v = m.group(1), m.group(2).strip()
                rec[k] = ([x.strip() for x in v.strip("[]").split(",")
                           if x.strip()] if k == "requirements" else v)
            elif header and raw.startswith("## "):
                break
        out.append((rel(f), rec))
    return out


def lessons_of(rid, lessons=None):
    return [(p, l) for p, l in (lessons if lessons is not None
                                else load_lessons())
            if rid in l.get("requirements", [])]


def load_block(name):
    """A top-level `name:` registry -> {entry: {field: text}}.

    Used to be its own hand-rolled per-line scanner, the same shape as
    parse_entries's old one; now it reads the same real-YAML document
    parse_entries reads, one section up, rather than re-scanning
    `REG.read_text()` a second way. requirements.yml's `is:`/`ships:`/
    `why:`/`open:` fields already need to be `>`/`|` blocks wherever their
    prose contains a `: ` or a ` #`, so real YAML can read the whole file
    as one document (2026-09-09); a hand-rolled
    reader that could not fold `>` itself would have needed teaching that
    indicator by hand a second time, so this one no longer tries."""
    merged = {}
    for path in ([SHARED_REG] if SHARED_REG else []) + [REG]:
        if path.is_file():
            doc = yaml.load(path.read_text(), Loader=_RegisterLoader) or {}
            merged.update(collapse_whitespace(doc.get(name) or {}))
    return merged


def own_block(name):
    """The `name:` block of this repository's own register only: what its own checks hold it to."""
    doc = yaml.load(REG.read_text(), Loader=_RegisterLoader) or {} if REG.is_file() else {}
    return collapse_whitespace(doc.get(name) or {})


def load_projects():
    return load_block("projects")


def load_drivers():
    """The guiding ideas the products grow towards. Deliberately not held to
    the well-formedness bar the requirements are - a driver rewritten until it
    reads like an acceptance criterion is no longer a driver."""
    return load_block("drivers")


def serves_of(req):
    v = req.get("serves")
    if isinstance(v, str):
        return {v} if v else set()
    return set(v or ())


def provisional_of(req):
    """The provisional entry, or None. A requirement may be built, traced and
    satisfied and still rest on something that expires - which is why this is
    a field and not a status. `parked` says a constraint is not being built;
    this says one is, on an assumption with a shelf life."""
    v = req.get("provisional")
    return v if isinstance(v, dict) and v else None


def overrides_of(req):
    """The requirements a provisional decision knowingly contradicts.

    DEV-12 said "an override of the fleet's own rule, taken knowingly" and did
    not say which rule, which is what made the override uncheckable: a person
    had to know the register well enough to guess. Naming ids makes the
    relation readable from both ends - forwards in `show`, and backwards in
    `impact`, the same way an obsolete requirement's markers are read."""
    v = provisional_of(req)
    if not v:
        return []
    o = v.get("overrides")
    if isinstance(o, str):
        return [o] if o else []
    return list(o or ())


def release_phrase(v):
    """`release` as a sentence rather than a token. The field is one word so
    it can be checked; the reader gets the word in a clause that says what it
    means for the release in front of them."""
    return {"blocks": "blocks a release at that phase",
            "reconsider": "must be reconsidered at a release, and does not "
                          "by itself stop one"}.get(
        v.get("release"), "says nothing about a release")


def provisional_faults(req):
    """What is wrong with a requirement's `provisional`, in words. Empty when
    there is nothing wrong or nothing there."""
    v = req.get("provisional")
    if v is None:
        return []
    if not isinstance(v, dict) or not v:
        return ["provisional is not a mapping of "
                f"{'/'.join(PROVISIONAL_KEYS)}"]
    out = []
    for k in sorted(set(v) - set(PROVISIONAL_KEYS)):
        out.append(f"provisional: {k} — not one of "
                   f"{', '.join(PROVISIONAL_KEYS)}")
    if not v.get("revisit"):
        out.append("provisional: no revisit — a marker with nothing to "
                   "re-examine is a flag, and a flag gets ignored")
    if not any(v.get(k) for k in PROVISIONAL_TRIGGERS):
        out.append("provisional: neither phase nor when — nothing would ever "
                   "make it due")
    if v.get("phase") and v["phase"] not in PHASES:
        out.append(f"provisional: phase: {v['phase']} — not one of "
                   f"{', '.join(PHASES)}")
    if not v.get("release"):
        out.append("provisional: no release — say whether this blocks a "
                   "release or is to be reconsidered at one")
    elif v["release"] not in RELEASES:
        out.append(f"provisional: release: {v['release']} — not one of "
                   f"{', '.join(RELEASES)}")
    o = v.get("overrides")
    if o is not None and not isinstance(o, (list, str)):
        out.append("provisional: overrides is not a list of requirement ids")
    return out


def accepts_shape(value):
    """None if `value` (an entry's raw `accepts`) is the list REG-1's own
    schema requires; the reason otherwise. `accepts: |` (a block scalar) is
    legal YAML but the wrong shape for this field, and parses through
    parse_entries as one string, not a list - load_register's FAULTS check,
    cmd_show's print guard and reqsplit.py's hard refuse all call this one
    function rather than each keeping its own copy that can drift from the
    others (found: reqsplit.py had one, cmd_show had none and silently
    printed the string one character per bullet)."""
    if value is None or isinstance(value, list):
        return None
    return "accepts: is a block scalar (one string), not a YAML list"


def projects_of(req, registry):
    """Which projects a requirement binds. `all` is expanded here so every
    caller sees a set of real names and none of them has to know the keyword."""
    v = req.get("projects")
    if v == ALL:
        return set(registry)
    if isinstance(v, str):
        return {v} if v else set()
    return set(v or ())


def scan_roots():
    """SCAN_DIRS that exist. A submodule among them is scanned like any
    directory when checked out - its markers point at this register - and is
    a FAULT when not: skipping it quietly would report its markers gone. So is a
    project whose `code:` no root reaches (#1188).
    Paths come from .gitmodules, so no git call."""
    gm = ROOT / ".gitmodules"
    subs = set(re.findall(r"^\s*path\s*=\s*(.+?)\s*$", gm.read_text(), re.M)) if gm.exists() else set()
    FAULTS.extend(unscanned_faults())
    for d in SCAN_DIRS:
        base = ROOT / d
        if d in subs and not (base / ".git").exists():
            FAULTS.append(f"{d}: a submodule that is not checked out, so its markers cannot be "
                          f"traced - git submodule update --init {d}")
        elif base.exists():
            yield base


def code_paths(field):
    """A project's `code:` -> the paths it claims, in order.

    Every comma-separated path in the field is returned, because a project
    routinely claims several — `projects.probe` names a directory and five
    files. Only the FIRST word is used to detect the one special case:
    `none yet` is a stated answer and not a path — `projects.server` uses it
    to say the server owns no tree, which is a fact worth writing down rather
    than an omission — and that first-word test is the same one `ships:`
    applies to its own field."""
    v = (field or "").strip()
    if not v or v.split()[0].rstrip(",-").lower() == "none":
        return []
    return [x.strip().rstrip("/") for x in v.split(",") if x.strip()]


def unscanned_code_paths(code):
    """The paths a project's `code:` claims that no SCAN_DIRS entry lies
    within or under, so their markers trace to nothing. #1188"""
    return [p for p in code_paths(code)
            if not any((s + "/").startswith(p + "/") or (p + "/").startswith(s + "/")
                       for s in SCAN_DIRS)]


def unscanned_faults():
    return [f"{n}: code: {p} lies outside every scan root, so its markers trace to "
            f"nothing - add it to SCAN_DIRS"
            for n, v in sorted(({} if IS_SHARED else own_block("projects")).items())
            for p in unscanned_code_paths(v.get("code"))]


def file_markers(f):
    """One file's markers -> [(req_id, line, kind, text)]."""
    lines = f.read_text(errors="replace").splitlines()
    md = f.suffix == ".md"
    out, open_at = [], None
    for n, line in ((n, x) for n, x in enumerate(lines, 1) if not md or MD_MARKER.search(x)):
        if MARK_END.search(line) and open_at:
            rid, start = open_at
            out.append((rid, start, "region", f"lines {start}-{n}"))
            open_at = None
            continue
        mb = MARK_BEGIN.search(line)
        if mb:
            open_at = (mb.group(1), n)
            continue
        mo = MARK_ONE.search(line)
        if mo:
            # Skip stacked @req lines, or `impact` quotes another requirement's marker as this one's code.
            ctx = next((l.strip() for l in lines[n:n + 5]
                        if l.strip() and "@req" not in l), "")
            out.extend((rid, n, "point", ctx[:64]) for rid in MARK_ID.findall(mo.group(1)))
    if open_at:
        print(f"warning: unterminated @req {open_at[0]} region in "
              f"{f}:{open_at[1]}", file=sys.stderr)
    return out


def code_markers(f, loaded):
    """file_markers(f) for a file the trace opens, else []."""
    if not scannable(f):
        return []
    r = f.resolve()
    if r == Path(__file__).resolve() or r in loaded:
        return []         # the scanner's own examples and a child register file are not code
    return file_markers(f)


def tracked_files(base):
    """A submodule's tracked paths, or None for a plain directory: a build leaves untracked files a runner's checkout keeps, and a marker in one is no code of ours."""
    if not (base / ".git").exists():
        return None
    try:
        r = subprocess.run(["git", "-C", str(base), "ls-files"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return set(r.stdout.splitlines()) if r.returncode == 0 else None


def scan_code():
    """Every @req marker in the tree -> {req_id: [(path, line, kind, text)]}"""
    hits = {}
    loaded = {p.resolve() for p in LOADED}
    for base in scan_roots():
        if base.is_file():  # a scan root may name one file, such as a top-level script
            files, base_dir = [base], base.parent
            tracked = None
        else:
            files, base_dir = sorted(base.rglob("*")), base
            tracked = tracked_files(base)
        for f in files:
            if tracked is not None and f.relative_to(base_dir).as_posix() not in tracked:
                continue
            for rid, n, kind, text in code_markers(f, loaded):
                hits.setdefault(rid, []).append((f.relative_to(ROOT), n, kind, text))
    return hits


def stray_markers():
    """Markers in tracked files that `scan_code` never opens.

    SCAN_DIRS is an allowlist, so a marker written anywhere else is invisible:
    the requirement looks untraced and the code looks unconstrained. Best
    effort — needs git, and stays quiet without it."""
    try:
        r = subprocess.run(["git", "-C", str(ROOT), "ls-files"],
                           capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return []
    except (OSError, subprocess.SubprocessError):
        return []
    scanned = tuple(d + "/" for d in SCAN_DIRS)
    scanned_files = set(SCAN_DIRS)
    loaded = {p.resolve() for p in LOADED}
    out = []
    for rel in r.stdout.splitlines():
        if not rel or rel.startswith(scanned) or rel in scanned_files or rel == "requirements.yml" or rel.startswith(VENDORED) or (
                SHARED_REG and (ROOT / rel).resolve().is_relative_to(SHARED_REG.parent)):
            continue
        out += [(rel, n, rid) for rid, n, _k, _t in code_markers(ROOT / rel, loaded)]
    return out


def dangling_references(reqs, ids):
    """`superseded_by`, `depends_on` and `provisional: overrides` all point
    from one requirement at another; this is every one of those links that
    resolves to nothing, names itself, or isn't an id at all.

    `superseded_by` takes the same shape as `depends_on`: one id, or a list
    when more than one requirement retires it at once — a list crashed this
    check with `TypeError: unhashable type: 'list'` before #586, so both are
    normalized to a list of targets the same way before anything is
    compared against `ids`."""
    dangling = []
    for r in reqs:
        sb = r.get("superseded_by")
        if isinstance(sb, list):
            sb_targets = [("superseded_by", t) for t in sb]
        elif sb:
            sb_targets = [("superseded_by", sb)]
        else:
            sb_targets = []
        for field, target in sb_targets + \
                             [("depends_on", d) for d in (r.get("depends_on") or [])] + \
                             [("provisional: overrides", o)
                              for o in overrides_of(r)]:
            if not isinstance(target, str):
                dangling.append(f"{r['id']:<8} {field}: expected one id, got "
                                f"a {type(target).__name__} ({target!r})")
            elif target not in ids:
                dangling.append(f"{r['id']:<8} {field}: {target} — no such requirement")
            elif target == r["id"]:
                dangling.append(f"{r['id']:<8} {field}: {target} — a "
                                f"requirement cannot override itself")
    return dangling


def shape_faults():
    """The root register file and every file of an included folder, if one is not the shape `register_format.py write` makes."""
    out = []
    for path in [LOADED[0], *FOLDER_FILES]:
        try:
            tidy = register_format.normalise(path.read_text())
        except register_format.FormatError as error:
            out.append(f"{rel(path)}: {error}")
            continue
        if tidy != path.read_text():
            out.append(f"{rel(path)}: not normalised: run python3 tools/register_format.py write")
    return out


def cmd_check(reqs, hits, _):
    ids = {r["id"] for r in reqs}
    bad = 0

    def report(heading, rows):
        nonlocal bad
        if not rows:
            return
        bad += 1
        print(("\n" if bad > 1 else "") + heading)
        for row in rows:
            print(f"  {row}")

    seen, dupes = set(), []
    for r in reqs:
        if r["id"] in seen:
            dupes.append(f"{r['id']:<8} defined more than once — "
                         f"only the first is ever found")
        seen.add(r["id"])
    report("the same id is used twice:", dupes)

    # The register's own shape, now that it is several files (REG-1). These
    # come first because everything below assumes the loader saw the whole
    # register: an include that failed is entries nobody checked, and a
    # `text:` that does not resolve is an argument nobody can read.
    report("the register's own structure — includes, text: links, prose "
           "files (reqsplit.py apply fixes the inline ones):",
           list(FAULTS) + shape_faults())
    report("prose files no entry links — an argument nobody can reach:",
           orphan_prose())
    lessons = load_lessons()
    lfaults = []
    for p, l in lessons:
        if not l.get("title"):
            lfaults.append(f"{p}: no `# title` line")
        if not l.get("requirements"):
            lfaults.append(f"{p}: names no requirement — a lesson that "
                           f"produced nothing is a diary entry")
        for x in l.get("requirements", []):
            if x not in ids:
                lfaults.append(f"{p}: requirements: {x} — no such requirement")
    report("lessons that do not resolve (see lessons/TEMPLATE.md):", lfaults)

    report("markers pointing at requirements that do not exist:",
           [f"{p}:{n}  @req {u}"
            for u in sorted(set(hits) - ids) for p, n, _k, _t in hits[u]])

    report("markers in files the scan never opens (add the directory to "
           "`scan:` in reqtrace.yml):",
           [f"{rel}:{n}  @req {rid}" for rel, n, rid in stray_markers()] if TRACES_CODE else [])

    report(f"requirements claimed implemented but not traceable to {REPOSITORY}'s code:",
           [f"{r['id']:<8} {r.get('title', '')}" for r in reqs
            if r["id"] not in hits and must_trace(r)])

    report("requirements with no acceptance criteria (not reconstructible):",
           [f"{r['id']:<8} {r.get('title', '')}"
            for r in reqs if not r.get("accepts")])

    # The register's own links were never checked — only code -> requirement
    # was. Pulled into its own function (#586) so a new kind of dangling
    # reference doesn't grow this function's own complexity.
    foreign = set().union(*regroot.foreign_ids().values()) if regroot.foreign_ids() else set()
    report("references between requirements that resolve to nothing (here, in the shared register or in "
           "another register's committed ids):",
           dangling_references(reqs, ids | foreign))
    report("shared entries and the repositories that keep them:", repository_faults(reqs))

    report(f"status outside the documented vocabulary "
           f"({', '.join(STATUSES)}):",
           [f"{r['id']:<8} status: {r.get('status', '(missing)')}"
            for r in reqs if r.get("status") not in STATUSES])

    report(f"kind outside the documented vocabulary "
           f"({', '.join(KINDS)}):",
           [f"{r['id']:<8} kind: {r.get('kind', '(missing)')}"
            for r in reqs if r.get("kind") not in KINDS])

    # A provisional decision that names no trigger, or nothing to re-examine,
    # is worse than none: it reads as "handled" and does nothing. The field is
    # only worth its weight if the malformed version is refused rather than
    # silently skipped.
    report("provisional decisions that would never come due:",
           [f"{r['id']:<8} {fault}"
            for r in reqs for fault in provisional_faults(r)])

    # --- which project is this a constraint on?
    #
    # The register is several codebases sharing one file, and before this
    # field existed nothing recorded which of them a given requirement bound.
    # A new project therefore inherited everything or nothing depending on who
    # was reading it, and neither answer was written down anywhere it could be
    # disagreed with. These three checks are what stop the field rotting back
    # into that: it cannot be omitted, it cannot name a project that does not
    # exist, and a project nothing binds is surfaced rather than left to be
    # noticed.
    registry = load_projects()
    report("the projects registry is missing or empty "
           "(requirements.yml needs a `projects:` block):",
           ["requirements.yml has no projects: block"] if not registry else [])
    report("projects registered without saying what they are or where "
           "their code lives:",
           [f"{n:<12} missing: {', '.join(k for k in ('is', 'code') if not v.get(k))}"
            for n, v in sorted(registry.items())
            if not (v.get("is") and v.get("code"))])

    report("requirements that do not say which project they bind:",
           [f"{r['id']:<8} {r.get('title', '')}" for r in reqs
            if not projects_of(r, registry)])

    unknown = []
    for r in reqs:
        for name in sorted(projects_of(r, registry) - set(registry)):
            unknown.append(f"{r['id']:<8} projects: {name} — no such project")
    report("requirements naming a project the registry does not define:",
           unknown)

    own_projects = own_block("projects")
    bound = set()
    for r in reqs:
        if not r.get("_shared") and r.get("projects") != ALL:
            bound |= projects_of(r, registry) & set(registry)
    report("projects this register declares that none of its requirements binds — either the project is "
           "undescribed or the registry entry is stale:",
           [f"{n:<12} {own_projects[n].get('is', '')[:60]}"
            for n in sorted(set(own_projects) - bound)] if not IS_SHARED else [])

    # --- and why does any of it exist?
    #
    # Drivers are the other half of the same question. `projects` says what a
    # requirement binds; `serves` says what it is for. The relation is many to
    # many in both directions, so this is a loose field on purpose: a
    # requirement may serve no driver, and a driver may be served by nothing
    # yet and still be worth keeping. What must not happen is a `serves:`
    # naming something that is not in the register, because then the relation
    # silently stops being readable in the direction that matters.
    drivers = load_drivers()
    unknown_d = []
    for r in reqs:
        for name in sorted(serves_of(r) - set(drivers)):
            unknown_d.append(f"{r['id']:<8} serves: {name} — no such driver")
    report("requirements naming a driver the register does not define:",
           unknown_d)

    served = set()
    for r in reqs:
        served |= serves_of(r) & set(drivers)
    unserved = sorted(set(drivers) - served)
    if unserved:
        print(("\n" if bad else "")
              + "drivers nothing serves yet — not a defect, a driver may "
                "shape something later:")
        for n in unserved:
            print(f"  {n:<18} {drivers[n].get('is', '')[:58]}")

    # Not a failure: an obsolete requirement keeping its markers is how the
    # removal backlog is recorded. It just has to be visible.
    retiring = [r for r in reqs
                if r.get("status") == "obsolete" and hits.get(r["id"])]
    if retiring:
        print(("\n" if bad else "")
              + "obsolete, still shaping the code — the removal backlog:")
        for r in retiring:
            print(f"  {r['id']:<8} {len(hits[r['id']]):>2} traced site(s), "
                  f"superseded by {r.get('superseded_by', '(nothing named)')}"
                  f"   — reqtrace impact {r['id']}")
            live = [x["id"] for x in reqs
                    if r["id"] in (x.get("depends_on") or [])
                    and x.get("status") != "obsolete"]
            if live:
                print(f"           still depended on by {', '.join(live)}")

    # Not a failure either, and for the same reason as the block above: a
    # provisional decision is a work list, and a work list nobody is shown is
    # a work list nobody does.
    prov = [r for r in reqs if provisional_of(r)]
    if prov:
        print(("\n" if bad or retiring else "")
              + "provisional — built on an assumption that expires:")
        for r in prov:
            v = provisional_of(r)
            due = (f"at {v['phase']}" if v.get("phase") else "on a condition")
            over = overrides_of(r)
            print(f"  {r['id']:<8} {v.get('release', '?'):<11} {due:<20} "
                  f"{r.get('title', '')[:34]}")
            if over:
                print(f"           overrides {', '.join(over)}")
        print("           — reqtrace revisit, reqtrace release-check <phase>")

    # Not a failure, for the same reason the provisional list is not: a
    # `done` traced into a source no lab compiles is, for that part, a claim
    # waiting for evidence, and this list is where that evidence is asked
    # for. Partly is enough — a requirement with lab-compilable code as well
    # still has a hardware-only region nothing has run.
    hw = [r for r in reqs
          if r.get("status") == "done" and not r.get("glass")
          and any(hardware_only(p) for p, _n, _k, _t in hits.get(r["id"], []))]
    if hw:
        print(("\n" if bad or retiring or prov else "")
              + "done by reading — traced into sources no lab compiles, and "
                "no glass: evidence:")
        for r in hw:
            files = sorted({Path(p).as_posix()
                            for p, _n, _k, _t in hits[r["id"]]
                            if hardware_only(p)})
            print(f"  {r['id']:<8} {r.get('title', '')[:44]:<44} "
                  f"{', '.join(files)}")
        print("           — add glass: board, image version, date, what was "
              "seen, where the capture is")

    # Also not a failure: a hypothesis is the honest form of a mechanism that
    # nothing has shown yet. What is worth a line is a `done` still carrying
    # one, because `done` says the accepts lines are met and the entry says
    # the mechanism is unobserved.
    hyp = [r for r in reqs if r.get("hypothesis")]
    if hyp:
        print(("\n" if bad or retiring or prov or hw else "")
              + "hypotheses — mechanisms not yet observed on the tier that "
                "can see them:")
        for r in hyp:
            flag = ("  done with an unobserved mechanism — show it, or "
                    "make it next" if r.get("status") == "done" else "")
            print(f"  {r['id']:<8} [{r.get('status', '?')}] "
                  f"{r.get('title', '')[:44]}{flag}")

    if not bad:
        print(f"{chr(10) if retiring or prov or hw or hyp else ''}ok — "
              f"{len(reqs)} requirements, "
              f"{sum(len(v) for v in hits.values())} markers, "
              f"all resolvable")
    return 1 if bad else 0


def find(reqs, rid):
    for r in reqs:
        if r["id"] == rid:
            return r
    sys.exit(f"reqtrace: no requirement {rid!r}")


def print_accepts(r):
    """The `accepted when` section of `show` - a clean diagnostic line
    instead of exploding a malformed accepts into one bullet per character,
    via the one shared accepts_shape check. Pulled out of cmd_show itself:
    the only section there with real internal branching, among many flat
    `if r.get(X): print(...)` ones."""
    print("\n  accepted when")
    fault = accepts_shape(r["accepts"])
    if fault:
        print(f"    ! {fault}")
    else:
        for acc in r["accepts"]:
            print(f"    - {acc}")


def cmd_show(reqs, hits, a):
    r = find(reqs, a.id)
    print(f"{r['id']}  {r.get('title', '')}   [{r.get('status', '?')}]")
    if r.get("text"):
        # Rendered below, from the file, so one command still reads the whole
        # entry; the path is here for whoever is about to edit it.
        src = ORIGIN.get(r["id"], ("requirements.yml", 0))[0]
        print(f"  prose        {Path(src).parent.joinpath(r['text']).as_posix()}")
    if r.get("need"):
        print("\n  need")
        for line in wrap(r["need"]):
            print(f"    {line}")
    if r.get("accepts"):
        print_accepts(r)
    if r.get("depends_on"):
        print(f"\n  depends on   {', '.join(r['depends_on'])}")
    if r.get("superseded_by"):
        print(f"  superseded by {r['superseded_by']}")
    if r.get("issue"):
        print(f"  issue        #{r['issue']}")
    v = provisional_of(r)
    if v:
        # Reading a requirement has to reveal that part of it is on loan.
        # Anyone who gets as far as `show` and not as far as `revisit` is
        # exactly the reader this field was added for.
        print("\n  provisional — right today, on an assumption that expires")
        if v.get("phase"):
            print(f"    due at   {v['phase']}")
        if v.get("when"):
            label = "or when" if v.get("phase") else "when"
            for i, line in enumerate(wrap(v["when"], 62)):
                print(f"    {label if not i else '':<8} {line}")
        if v.get("release"):
            for i, line in enumerate(wrap(release_phrase(v), 62)):
                print(f"    {'release' if not i else '':<8} {line}")
        for o in overrides_of(r):
            t = next((x for x in reqs if x["id"] == o), None)
            print(f"    overrides {o} — {t.get('title', '') if t else '?'}"
                  f"  [{t.get('status', '?') if t else 'no such requirement'}]")
        for i, line in enumerate(wrap(v.get("revisit", ""), 62)):
            print(f"    {'revisit' if not i else '':<8} {line}")
    if r.get("note"):
        print("\n  note")
        for line in wrap(r["note"]):
            print(f"    {line}")
    if r.get("glass"):
        print("\n  on glass")
        for line in wrap(r["glass"]):
            print(f"    {line}")
    if r.get("hypothesis"):
        print("\n  hypothesis — not yet observed on the tier that can see it")
        for line in wrap(r["hypothesis"]):
            print(f"    {line}")
    if r.get("costs"):
        print("\n  measured cost")
        for k, v in r["costs"].items():
            print(f"    {k:<22} {v}")
    ls = lessons_of(r["id"])
    if ls:
        # The history that made somebody write this - what was wrong before,
        # on which tier it was seen. One command away, or it is invisible.
        print("\n  lessons — what happened, and produced this")
        for p, l in ls:
            print(f"    {p:<38} {l.get('title', '')[:60]}")
    print("\n  in the code")
    for p, n, _kind, text in hits.get(r["id"], []):
        print(f"    {str(p) + ':' + str(n):<38} {text}")
    if r["id"] not in hits:
        print("    (nothing yet)")


def cmd_impact(reqs, hits, a):
    r = find(reqs, a.id)
    dependents = [x["id"] for x in reqs if a.id in (x.get("depends_on") or [])]
    regions = hits.get(a.id, [])

    print(f"If {r['id']} ({r.get('title', '')}) is retired:\n")
    if r.get("superseded_by"):
        print(f"  superseded by {r['superseded_by']} — "
              f"the sites below are what is left to remove\n")
    print(f"  {len(regions)} code region(s) exist only to satisfy it —")
    for p, n, _kind, text in regions:
        print(f"    {str(p) + ':' + str(n):<38} {text}")
    if not regions:
        print("    (none traced — either not built, or not annotated)")
    if dependents:
        print(f"\n  {len(dependents)} requirement(s) depend on it and would need "
              f"re-examining:")
        for d in dependents:
            print(f"    {d:<8} {find(reqs, d).get('title', '')}")
    overriders = [x for x in reqs if a.id in overrides_of(x)]
    if overriders:
        # The same reading as the removal backlog one level up: an obsolete
        # requirement's markers are what still has to go, and a policy
        # requirement's overriders are what is standing on it right now.
        print(f"\n  {len(overriders)} provisional decision(s) currently "
              f"override it:")
        for x in overriders:
            v = provisional_of(x)
            due = (f"due at {v['phase']}" if v.get("phase")
                   else "due on a condition")
            verdict = ("blocks a release" if v.get("release") == "blocks"
                       else "to reconsider at a release")
            print(f"    {x['id']:<8} {due}, {verdict}"
                  f"   — reqtrace show {x['id']}")
    if r.get("costs"):
        print("\n  reclaimed:")
        for k, v in r["costs"].items():
            print(f"    {k:<22} {v}")


def cmd_cost(reqs, _hits, __):
    rows = [r for r in reqs if r.get("costs")]
    print(f"{'ID':<8} {'REQUIREMENT':<38} MEASURED PENALTY")
    for r in rows:
        costs = "  ".join(f"{k}={v}" for k, v in r["costs"].items())
        print(f"{r['id']:<8} {r.get('title', '')[:38]:<38} {costs}")


def cmd_map(reqs, hits, _):
    """`!` marks a row where the status and the code disagree — the only rows
    worth looking at. `next` with no code is the expected state, not a defect;
    `obsolete` with code is the removal backlog and gets its own mark."""
    print(f"{'ID':<8} {'STATUS':<8} {'SITES':>5}  REQUIREMENT")
    for r in reqs:
        n = len(hits.get(r["id"], []))
        st = r.get("status")
        if st == "obsolete" and n:
            flag = "-"
        elif st in ("done", "gap") and not n:
            flag = "!"
        elif st in ("next", "parked") and n:
            flag = "!"
        else:
            flag = " "
        print(f"{r['id']:<8} {r.get('status', '?'):<8} {n:>5}{flag} {r.get('title', '')}")
    print("\n  !  status and code disagree     "
          "-  obsolete but still in the code (reqtrace impact)")


def cmd_projects(reqs, hits, _):
    """The projects, and the edges that cross between them — a dependency
    leaving a project is where two of them are coupled, and those are the
    edges that make a change in one land in another."""
    registry = load_projects()
    of = {r["id"]: projects_of(r, registry) for r in reqs}

    for name in sorted(registry):
        rows = [r for r in reqs if name in of[r["id"]]]
        done = sum(1 for r in rows if r.get("status") == "done")
        binds_all = [r["id"] for r in rows if r.get("projects") == ALL]
        print(f"\n=== {name}  ({done}/{len(rows)} done) ===")
        print(f"  {registry[name].get('is', '')}")
        print(f"  code: {registry[name].get('code', '')}")
        for r in rows:
            shared = sorted(of[r["id"]] - {name})
            tail = ("   (binds every project)" if r.get("projects") == ALL
                    else f"   (also {', '.join(shared)})" if shared else "")
            print(f"  {r['id']:<8} {r.get('status','?'):<9} "
                  f"{r.get('title','')}{tail}")
        if binds_all:
            print(f"  binds every project: {', '.join(binds_all)}")
        crossing = []
        for r in rows:
            for d in (r.get("depends_on") or []):
                if d in of and name not in of[d]:
                    crossing.append(f"{r['id']} -> {d} ({'/'.join(sorted(of[d]))})")
        if crossing:
            print(f"  couples out to: {', '.join(crossing)}")


def cmd_driver(reqs, hits, a):
    """One driver, and everything serving it. The register already answers
    "what did this constraint put in the tree"; this answers "and why is the
    constraint there", which is the same question one level up."""
    drivers = load_drivers()
    if a.name not in drivers:
        print(f"no such driver: {a.name}\n"
              f"registered: {', '.join(sorted(drivers))}")
        return 2
    print(f"{a.name}\n  {drivers[a.name].get('is', '')}\n")
    rows = [r for r in reqs if a.name in serves_of(r)]
    if not rows:
        print("  nothing serves this yet.")
        return 0
    for r in rows:
        also = sorted(serves_of(r) - {a.name})
        print(f"  {r['id']:<8} {r.get('status','?'):<9} {r.get('title','')}")
        if also:
            print(f"           also serves: {', '.join(also)}")
    return 0


def cmd_revisit(reqs, hits, a):
    """Every decision taken under an assumption that expires, grouped by what
    would make it due.

    `impact` answers "what did this constraint put in the tree" for a
    constraint that has stopped being true. This answers the question one step
    before it: which constraints are still true only because of where the
    project is, and what has to be looked at again when it moves. Without it
    the answer lives in the prose of a dozen `need` blocks, which is to say
    nobody has it.
    """
    rows = [r for r in reqs if provisional_of(r)]
    if getattr(a, "phase", None):
        if a.phase not in PHASES:
            print(f"no such phase: {a.phase}\n"
                  f"registered: {', '.join(PHASES)}")
            return 2
        rows = [r for r in rows if provisional_of(r).get("phase") == a.phase]

    stage = current_stage()
    if stage:
        print(f"the register's stage today is {stage}.")
    if not rows:
        print("nothing is recorded as provisional.")
        return 0
    print(f"\n{len(rows)} provisional decision(s) — each right today, and "
          f"resting on something that expires.")

    groups = []
    for phase in PHASES:
        g = [r for r in rows if provisional_of(r).get("phase") == phase]
        if g:
            groups.append((f"due at {phase}", g))
    cond = [r for r in rows if not provisional_of(r).get("phase")]
    if cond:
        groups.append(("due on a condition, at no particular phase", cond))

    for heading, g in groups:
        print(f"\n=== {heading} ===")
        for r in g:
            v = provisional_of(r)
            n = len(hits.get(r["id"], []))
            print(f"  {r['id']:<8} {r.get('status', '?'):<9} "
                  f"{r.get('title', '')}")
            for o in overrides_of(r):
                t = next((x for x in reqs if x["id"] == o), None)
                print(f"           {'overrides':<9} {o} — "
                      f"{t.get('title', '') if t else '(no such requirement)'}"
                      f"  [{t.get('status', '?') if t else '?'}]")
            for i, line in enumerate(wrap(release_phrase(v), 58)):
                print(f"           {'release' if not i else '':<9} {line}")
            if v.get("when"):
                label = "or when" if v.get("phase") else "when"
                for i, line in enumerate(wrap(v["when"], 58)):
                    print(f"           {label if not i else '':<9} {line}")
            for i, line in enumerate(wrap(v["revisit"], 58)):
                print(f"           {'revisit' if not i else '':<9} {line}")
            print(f"           {'in code':<9} {n} traced site(s)")
    return 0


def cmd_release_check(reqs, hits, a):
    """Stand in front of a release and be told what has to be resolved first.

    `revisit` lists what is provisional. This answers the narrower question a
    release asks: of the things due at the phase I am about to move into,
    which ones must be settled, and which ones must a person look at and say
    yes to. A provisional entry is unresolved by definition - resolving one
    means editing the register, either re-arguing the decision and deleting
    the block or changing the decision itself - so there is no second place
    for a "resolved" flag to rot in.

    Exit status copies tools/idfcheck.py for the reason idfcheck gives:
    0 nothing due at that phase blocks, 1 something does, 2 the question could
    not be asked. 2 is deliberately not 0 - the case that earns it here is a
    blocking decision whose trigger is a condition about the world that no
    tool in this repository can evaluate, and reporting that as a pass would
    be exactly the lie the three-valued codes exist to prevent.
    """
    if not reqs:
        print("release-check: the register parsed to no requirements at all, "
              "so nothing was checked.", file=sys.stderr)
        return 2
    if a.phase not in PHASES:
        print(f"release-check: no such phase: {a.phase}\n"
              f"  registered: {', '.join(PHASES)}", file=sys.stderr)
        return 2

    prov = [(r, provisional_of(r)) for r in reqs if provisional_of(r)]
    due = [(r, v) for r, v in prov if v.get("phase") == a.phase]
    cond = [(r, v) for r, v in prov if not v.get("phase")]

    blocking = [(r, v) for r, v in due if v.get("release") == "blocks"]
    advisory = [(r, v) for r, v in due if v.get("release") == "reconsider"]
    unaskable = [(r, v) for r, v in cond if v.get("release") == "blocks"]
    cond_adv = [(r, v) for r, v in cond if v.get("release") == "reconsider"]

    stage = current_stage()
    print(f"release-check {a.phase}"
          + (f" — the register says the project is at {stage} today." if stage
             else ""))

    def block(heading, rows):
        if not rows:
            return
        print(f"\n{heading}")
        for r, v in rows:
            print(f"  {r['id']:<8} {r.get('status', '?'):<9} "
                  f"{r.get('title', '')}")
            for o in overrides_of(r):
                t = next((x for x in reqs if x["id"] == o), None)
                print(f"           overrides {o} — "
                      f"{t.get('title', '') if t else '(no such requirement)'}"
                      f"  [{t.get('status', '?') if t else '?'}]")
            if v.get("when"):
                for i, line in enumerate(wrap(v["when"], 58)):
                    print(f"           {'when' if not i else '':<9} {line}")
            # The first sentence and a pointer, not the whole argument. A gate
            # is read standing up; `revisit` and `show` are read sitting down,
            # and printing the paragraph here buries the list under it.
            for i, line in enumerate(wrap(opening(v.get("revisit", "")), 58)):
                print(f"           {'revisit' if not i else '':<9} {line}")
            print(f"           {'':<9} — reqtrace show {r['id']}")

    block(f"must be RESOLVED before a {a.phase} release "
          f"({len(blocking)}):", blocking)
    block(f"must be RECONSIDERED, and somebody has to say yes "
          f"({len(advisory)}):", advisory)
    block(f"BLOCKS a release and is due on a condition this tool cannot "
          f"evaluate ({len(unaskable)}):", unaskable)
    block(f"to reconsider, due on a condition rather than on this phase "
          f"({len(cond_adv)}):", cond_adv)

    if not (blocking or advisory or unaskable or cond_adv):
        print(f"\nnothing provisional is due at {a.phase}.")

    if blocking:
        print(f"\nrelease-check {a.phase}: {len(blocking)} must be resolved, "
              f"{len(advisory)} to reconsider — not ready.")
        return 1
    if unaskable:
        print(f"\nrelease-check {a.phase}: {len(unaskable)} blocking "
              f"decision(s) hang on a condition about the world that this "
              f"tool cannot check. Not a pass.")
        return 2
    print(f"\nrelease-check {a.phase}: nothing blocks, "
          f"{len(advisory) + len(cond_adv)} to reconsider.")
    return 0


def cmd_project(reqs, hits, a):
    """One project's whole constraint set — the point of the exercise, because
    "these constraints apply to that project" is only true if somebody can ask
    for the list and read it."""
    registry = load_projects()
    if a.name not in registry:
        print(f"no such project: {a.name}\n"
              f"registered: {', '.join(sorted(registry))}")
        return 2
    of = {r["id"]: projects_of(r, registry) for r in reqs}
    rows = [r for r in reqs if a.name in of[r["id"]]]

    print(f"{a.name} — {registry[a.name].get('is', '')}")
    print(f"code: {registry[a.name].get('code', '')}")
    print(f"\n{len(rows)} requirement(s) bind this project.\n")
    for r in rows:
        n = len(hits.get(r["id"], []))
        scope = ("every project" if r.get("projects") == ALL
                 else "shared with " + ", ".join(sorted(of[r["id"]] - {a.name}))
                 if len(of[r["id"]]) > 1 else "this project only")
        print(f"  {r['id']:<8} {r.get('status','?'):<9} {r.get('kind','?'):<11} "
              f"{r.get('title','')}")
        print(f"           {scope}; {n} traced site(s)")

    outside = []
    for r in rows:
        for d in (r.get("depends_on") or []):
            if d in of and a.name not in of[d]:
                outside.append(f"{r['id']} depends on {d} "
                               f"({'/'.join(sorted(of[d]))})")
    if outside:
        print("\nwhat this project rests on from outside it:")
        for line in outside:
            print(f"  {line}")
    return 0


def current_stage():
    """`meta.stage` — where the project says it is. Read so `revisit` can put
    what is owed next to where we are, rather than leaving the reader to
    remember. Best effort: the field is prose, not a gate."""
    inside = False
    for raw in REG.read_text().splitlines():
        if raw.startswith("#"):
            continue
        if raw and not raw[0].isspace():
            if raw.rstrip() == "meta:":
                inside = True
                continue
            if inside:
                break
        elif inside:
            m = re.match(r"  stage:\s*(.+)$", raw)
            if m:
                return m.group(1).strip()
    return ""


def opening(text, limit=240):
    """The first sentence of an argument, for the places that need the gist
    and not the paragraph. Abbreviations are not worth handling: the register
    writes prose, and a wrong split costs a reader one clause."""
    out = ""
    for part in text.replace("? ", ". ").split(". "):
        if out and len(out) + len(part) > limit:
            break
        out = f"{out}. {part}".strip(". ") if out else part
        if len(out) >= 60:
            break
    return (out + ".") if out and not out.endswith(".") else out


def wrap(text, width=72):
    words, line, out = text.split(), "", []
    for w in words:
        if len(line) + len(w) + 1 > width:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    if line:
        out.append(line)
    return out


def main():
    p = argparse.ArgumentParser(prog="reqtrace", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    sub.add_parser("cost").set_defaults(fn=cmd_cost)
    sub.add_parser("map").set_defaults(fn=cmd_map)
    sub.add_parser("projects", help="the projects, and where they couple"
                   ).set_defaults(fn=cmd_projects)
    s = sub.add_parser("driver", help="one driver, and what serves it")
    s.add_argument("name")
    s.set_defaults(fn=cmd_driver)
    s = sub.add_parser("revisit",
                       help="decisions taken under an assumption that expires")
    s.add_argument("phase", nargs="?")
    s.set_defaults(fn=cmd_revisit)
    s = sub.add_parser("release-check",
                       help="what must be resolved before a release at a phase")
    s.add_argument("phase")
    s.set_defaults(fn=cmd_release_check)
    s = sub.add_parser("project", help="one project's whole constraint set")
    s.add_argument("name")
    s.set_defaults(fn=cmd_project)
    s = sub.add_parser("show"); s.add_argument("id"); s.set_defaults(fn=cmd_show)
    s = sub.add_parser("impact"); s.add_argument("id"); s.set_defaults(fn=cmd_impact)
    a = p.parse_args()
    reqs = load_all()
    if FAULTS and a.cmd != "check":
        print(f"reqtrace: {len(FAULTS)} structural fault(s) in the register; "
              f"`reqtrace check` lists them", file=sys.stderr)
    sys.exit(a.fn(reqs, scan_code(), a) or 0)


if __name__ == "__main__":
    main()
