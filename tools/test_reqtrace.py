#!/usr/bin/env python3
"""
The register's reader and its splitter, held to REG-1 on a tree built for
the purpose: an include is followed, a cycle is refused by name, a `text:`
that resolves to nothing is a fault, a prose file nobody links is an orphan,
a lesson names what it produced, and `reqsplit apply` moves prose out of a
register and proves it reads back the same - then does nothing on a second
run. Plain asserts, no pytest, runs in a tinylab: `python3 tools/test_reqtrace.py`.

@req REG-1
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reqtrace  # noqa: E402
import register_format  # noqa: E402
import reqsplit  # noqa: E402

ROOT_HEAD = """meta:
  project: t
  stage: proof of concept

projects:

  one:
    is: a project
    code: one/

drivers:

  why:
    is: because

"""

MONO = ROOT_HEAD + """requirements:

  # a comment between entries stays where it is

  - id: T-1
    projects: [one]
    kind: constraint
    title: The first
    need: >
      First paragraph of the argument, folded
      over two lines.

      #25's number opens this line, and the inline reader dropped it.
      Second paragraph.
    accepts:
      - "something observable, spelled out across two physical
         lines"
    depends_on: [T-2]
    status: next
    note: >
      A note.

  - id: T-2
    projects: [one]
    kind: capability
    title: The second
    need: >
      Short.
    accepts:
      - "another thing"
    status: done
    costs: {bytes: 12}
"""

checks = 0


def ok(cond, what):
    global checks
    assert cond, what
    checks += 1


def tree():
    return Path(tempfile.mkdtemp(prefix="test-reqtrace-"))


def test_split_and_prove():
    d = tree()
    reg = d / "requirements.yml"
    reg.write_text(MONO)
    before = reqtrace.parse_entries(MONO)[0]
    ok(before[0]["accepts"] ==
       ["something observable, spelled out across two physical lines"],
       "a wrapped accepts item is not truncated to its first line")
    files = reqsplit.register_files(reg)
    ok(files == [reg], "one file, no includes")
    new, prose, notes = reqsplit.split_file(reg, MONO, {})
    ok(set(p.name for p in prose) == {"T-1.md", "T-2.md"}, "two prose files")
    ok("    text: requirements/T-1.md" in new and "    need:" not in new
       and "    accepts:" not in new and "    note:" not in new,
       "links in, prose out")
    ok("  # a comment between entries stays where it is" in new,
       "comments survive")
    ok("    costs: {bytes: 12}" in new, "an inline map is untouched")
    okk, lines = reqsplit.prove(files, {reg: new, **prose}, reg)
    ok(okk, "the split proves equivalent: " + "\n".join(lines))
    ok(any("restored" in l and "T-1" in l for l in lines),
       "the `#` line is named as restored")
    # write it, load it, compare field by field against the inline view
    for p, t in {reg: new, **prose}.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t)
    after = reqtrace.load_register(reg)
    ok(not reqtrace.FAULTS, f"no faults: {reqtrace.FAULTS}")
    ok([r["id"] for r in after] == ["T-1", "T-2"], "same ids, same order")
    for b, a in zip(before, after):
        for k in b:
            if b["id"] == "T-1" and k == "need":
                ok(a[k] == b[k].replace("over two lines. Second",
                                        "over two lines. #25's number opens "
                                        "this line, and the inline reader "
                                        "dropped it. Second"),
                   "T-1 need is the old value plus the restored line")
            else:
                ok(a[k] == b[k], f"{b['id']} {k} unchanged")
    ok(after[0]["text"] == "requirements/T-1.md", "text: is the link")
    md = (d / "requirements" / "T-1.md").read_text()
    ok(md.startswith("# T-1 — The first\n\n## need\n\nFirst paragraph"),
       "prose file shape")
    ok("\n\n#25's number" in md, "paragraph breaks are kept for a reader")
    ok("## accepts\n\n- something observable, spelled out across two "
       "physical lines" in md,
       "accepts section, a wrapped item folded to one line")
    ok("## note\n\nA note." in md, "note section")
    # a second run has nothing to do
    new2, prose2, _n = reqsplit.split_file(reg, reg.read_text(),
                                           {p.resolve(): p.read_text()
                                            for p in prose})
    ok(new2 == reg.read_text() and not prose2, "idempotent")
    # a title edit re-syncs the heading; an inline need beside an existing
    # text: merges (accepts is already out by now, so the anchor is text:)
    edited = reg.read_text().replace("title: The first", "title: The first, renamed")
    edited = edited.replace("    text: requirements/T-1.md",
                            "    need: >\n      Rewritten inline after the split.\n"
                            "    text: requirements/T-1.md")
    new3, prose3, notes3 = reqsplit.split_file(reg, edited,
                                               {p.resolve(): p.read_text()
                                                for p in prose})
    ok("    need:" not in new3 and new3.count("text: requirements/T-1.md") == 1,
       "the inline need is moved, the link is not duplicated")
    t1 = next(t for p, t in prose3.items() if p.name == "T-1.md")
    ok(t1.startswith("# T-1 — The first, renamed") and
       "Rewritten inline after the split." in t1 and "## note\n\nA note." in t1,
       "heading re-synced, need replaced, note kept")
    ok(any("replaces the section" in n for n in notes3), "the merge is said")


def test_split_ignores_blank_spacing():
    register_path = tree() / "requirements.yml"
    new, prose, _notes = reqsplit.split_file(register_path, MONO, {})
    spaced = {path.resolve(): text.replace("\n\n## ", "\n## ") + "\n\n"
              for path, text in prose.items()}
    ok(not reqsplit.split_file(register_path, new, spaced)[1],
       "a trailing blank line or a closed-up heading is not rewritten")


def test_include_cycle_and_faults():
    d = tree()
    (d / "child").mkdir()
    (d / "requirements.yml").write_text(
        ROOT_HEAD + "include:\n  - child/requirements.yml\n\nrequirements:\n\n"
        "  - id: R-1\n    projects: [one]\n    kind: constraint\n"
        "    title: Root\n    text: requirements/R-1.md\n"
        "    accepts:\n      - \"x\"\n    status: next\n")
    (d / "requirements").mkdir()
    (d / "requirements" / "R-1.md").write_text(
        "# R-1 — Root\n\n## need\n\nWhy.\n\n## note\n\nA note.\n")
    (d / "requirements" / "orphan.md").write_text("# X-9 — nobody\n")
    (d / "requirements" / "CLAUDE.md").write_text("# requirements/ — orientation\n")
    (d / "child" / "requirements.yml").write_text(
        "requirements:\n\n  - id: C-1\n    projects: [one]\n"
        "    kind: capability\n    title: Child\n    text: requirements/C-1.md\n"
        "    accepts:\n      - \"y\"\n    status: next\n    depends_on: [R-1]\n")
    (d / "child" / "requirements").mkdir()
    (d / "child" / "requirements" / "C-1.md").write_text(
        "# C-1 — Child\n\n## need\n\nBecause.\n")
    reqs = reqtrace.load_register(d / "requirements.yml")
    ok([r["id"] for r in reqs] == ["R-1", "C-1"], "root first, then child")
    ok(not reqtrace.FAULTS, f"clean include: {reqtrace.FAULTS}")
    ok(reqs[0]["need"] == "Why." and reqs[0]["note"] == "A note."
       and reqs[1]["need"] == "Because.", "prose folded in from both files")
    ok(reqtrace.ORIGIN["C-1"][0].endswith("child/requirements.yml"),
       "origin names the child file")
    ok(reqtrace.orphan_prose() == [reqtrace.rel(d / "requirements" / "orphan.md")],
       f"the orphan is listed and requirements/CLAUDE.md is not: "
       f"{reqtrace.orphan_prose()}")
    # a cycle: the child includes the root
    (d / "child" / "requirements.yml").write_text(
        "include: [../requirements.yml]\n"
        + (d / "child" / "requirements.yml").read_text())
    reqs = reqtrace.load_register(d / "requirements.yml")
    ok([r["id"] for r in reqs] == ["R-1", "C-1"], "a cycle still loads once")
    ok(any(f.startswith("include cycle:") and "->" in f for f in reqtrace.FAULTS),
       f"the cycle is named: {reqtrace.FAULTS}")
    # a missing include, a dangling text, a wrong heading, an unknown section
    (d / "requirements.yml").write_text(
        ROOT_HEAD + "include: [nowhere.yml]\n\nrequirements:\n\n"
        "  - id: R-1\n    projects: [one]\n    kind: constraint\n"
        "    title: Root\n    text: requirements/gone.md\n"
        "    accepts:\n      - \"x\"\n    status: next\n"
        "  - id: R-2\n    projects: [one]\n    kind: constraint\n"
        "    title: Two\n    text: requirements/R-1.md\n"
        "    need: >\n      inline too\n"
        "    accepts:\n      - \"x\"\n    status: next\n")
    (d / "requirements" / "R-1.md").write_text(
        "# R-1 — Root\n\n## need\n\nWhy.\n\n## story\n\nno\n")
    reqtrace.load_register(d / "requirements.yml")
    f = "\n".join(reqtrace.FAULTS)
    ok("nowhere.yml: no such register file" in f, "missing include: " + f)
    ok("text: requirements/gone.md — no such file" in f, "dangling text: " + f)
    ok("its heading names R-1, not R-2" in f, "wrong heading: " + f)
    ok("section `## story` is not one of need, accepts, note" in f,
       "unknown section: " + f)
    ok("need: written inline and in requirements/R-1.md" in f, "conflict: " + f)


def test_prose_reader_refuses_silent_loss():
    """The bug this file exists to catch a repeat of: content with no
    heading, or a heading repeated once, used to be dropped without a trace
    (2026-09-07, requirements/UI-23.md and LAB-11.md on main). Both now
    raise from the shared reader, in both the folding form (`read_prose`)
    and the raw-lines form `reqsplit.parse_md` uses to merge."""
    stray = "# X-1 — title\n\nprose with no heading at all\n\n## need\n\nBody.\n"
    dup = "# X-1 — title\n\n## note\n\nFirst.\n\n## note\n\nSecond.\n"
    for text, want in [(stray, "content before any"), (dup, "repeated")]:
        try:
            reqtrace.split_sections(text)
            ok(False, f"should have raised for: {text!r}")
        except reqtrace.ProseError as e:
            ok(want in str(e), f"error names the problem: {e}")
    d = tree()
    (d / "requirements").mkdir()
    f = d / "requirements" / "X-1.md"
    f.write_text(stray)
    try:
        reqtrace.read_prose(f)
        ok(False, "read_prose should have raised")
    except reqtrace.ProseError as e:
        ok("X-1.md" in str(e), f"read_prose names the file: {e}")
    try:
        reqsplit.parse_md(dup, f)
        ok(False, "parse_md should have raised")
    except reqtrace.ProseError as e:
        ok("X-1.md" in str(e) and "repeated" in str(e),
           f"parse_md names the file and the problem: {e}")
    # load_register turns the same fault into a FAULTS entry rather than
    # crashing the whole load - one bad file must not hide every other one.
    (d / "requirements.yml").write_text(
        ROOT_HEAD + "requirements:\n\n  - id: X-1\n    projects: [one]\n"
        "    kind: constraint\n    title: title\n"
        "    text: requirements/X-1.md\n    accepts:\n      - \"x\"\n"
        "    status: next\n")
    reqs = reqtrace.load_register(d / "requirements.yml")
    ok([r["id"] for r in reqs] == ["X-1"], "the entry still loads")
    ok(any("content before any" in flt for flt in reqtrace.FAULTS),
       f"the loss is a fault, not silence: {reqtrace.FAULTS}")


def test_accepts_reads_as_a_list():
    """`## accepts` is read as a list of criteria, not folded into one
    string like `need`/`note`: a wrapped criterion is joined back into one
    item, and content before the first `- ` is refused rather than merged
    into whatever item came before it or dropped."""
    lines = ["- first criterion", "- second, wrapped", "  onto a second line"]
    ok(reqtrace.read_accepts_lines(lines) ==
       ["first criterion", "second, wrapped onto a second line"],
       "a wrap joins into the item still open")
    try:
        reqtrace.read_accepts_lines(["stray text before any item"])
        ok(False, "should have raised")
    except reqtrace.ProseError as e:
        ok("content before its first" in str(e), f"names the problem: {e}")


def _block_scalar_accepts_fixture():
    """One entry, `accepts: |` instead of a list - the shape both
    test_block_scalar_accepts_refused_clearly (reqsplit.py's path) and
    test_accepts_shape_guards_every_reader (load_register's path) need to
    trigger the same real regression, so they share one copy of it."""
    return ROOT_HEAD + """requirements:

  - id: T-1
    projects: [one]
    kind: constraint
    title: t
    accepts: |
      first criterion
      second criterion
    status: next
"""


def test_block_scalar_accepts_refused_clearly():
    """reqtrace.accepts_shape's docstring has the mechanism this guards
    against; this is the regression case, not synthetic - hit for real by
    three separate agents this session drafting CI-11's, PLG-47's and other
    entries, worked around each time by rewriting accepts as a list rather
    than the tool ever naming the real problem."""
    text = _block_scalar_accepts_fixture()
    try:
        reqsplit.split_file(Path("requirements.yml"), text, {})
        ok(False, "should have raised for a block-scalar accepts")
    except reqtrace.ProseError as e:
        msg = str(e)
        ok("T-1" in msg and "block scalar" in msg and "YAML list" in msg,
           f"names the entry and the actual problem, not a char-by-char "
           f"diff: {msg}")


def test_accepts_shape_guards_every_reader():
    """reqtrace.accepts_shape is the one place this check lives - proving it
    here at the unit level (list/None/string), then proving load_register
    actually calls it (a FAULTS entry, not a crash or a garbled read) closes
    the gap test_block_scalar_accepts_refused_clearly only proved for
    reqsplit.py's own path."""
    ok(reqtrace.accepts_shape(["a", "b"]) is None, "a real list passes")
    ok(reqtrace.accepts_shape(None) is None, "no accepts at all passes")
    fault = reqtrace.accepts_shape("one string, not a list")
    ok(fault and "block scalar" in fault and "YAML list" in fault,
       f"a string names the actual problem: {fault!r}")
    d = tree()
    (d / "requirements.yml").write_text(_block_scalar_accepts_fixture())
    reqs = reqtrace.load_register(d / "requirements.yml")
    ok([r["id"] for r in reqs] == ["T-1"], "the entry still loads")
    ok(any("T-1" in f and "block scalar" in f for f in reqtrace.FAULTS),
       f"load_register faults it rather than crashing or garbling: "
       f"{reqtrace.FAULTS}")


def test_wrapped_item_not_mistaken_for_a_mapping():
    """A wrapped register `accepts:` item whose continuation line happens to
    look like `word: value` (a natural sentence to write; nothing forbids
    a colon in one) must still fold into the open item, not be read as the
    field switching shape from a list to a mapping - which would silently
    replace every item already collected with a one-key dict."""
    text = """requirements:

  - id: T-1
    projects: [one]
    kind: constraint
    title: t
    accepts:
      - "first item that wraps
      onto: a continuation line shaped like a mapping key"
      - "second item"
    status: next
"""
    reqs = reqtrace.parse_entries(text)[0]
    ok(reqs[0]["accepts"] == [
        "first item that wraps onto: a continuation line shaped like a "
        "mapping key",
        "second item"],
       f"accepts stays a list, both items intact: {reqs[0]['accepts']!r}")


def test_lessons():
    d = tree()
    (d / "lessons").mkdir()
    (d / "lessons" / "TEMPLATE.md").write_text("# <title>\n\nrequirements: [<ID>]\n")
    (d / "lessons" / "twice-wrong.md").write_text(
        "# A mechanism written before it was seen was wrong twice\n\n"
        "requirements: [HW-15, HW-14]\ndate: 2026-09-01\n\n"
        "## what happened\n\nrequirements: [not-a-header]\n")
    saved = reqtrace.LESSONS
    try:
        reqtrace.LESSONS = d / "lessons"
        ls = reqtrace.load_lessons()
        ok(len(ls) == 1, "the template is not a lesson")
        p, l = ls[0]
        ok(l["requirements"] == ["HW-15", "HW-14"] and l["date"] == "2026-09-01",
           f"header read: {l}")
        ok(l["title"].startswith("A mechanism"), "title read")
        ok([x for x, _ in reqtrace.lessons_of("HW-14", ls)] == [p], "reverse index")
        ok(reqtrace.lessons_of("HW-1", ls) == [], "no false match")
    finally:
        reqtrace.LESSONS = saved


def test_dangling_references_handles_a_list_superseded_by():
    """#586: `superseded_by: [PLG-77, PLG-78, PLG-79]` - the natural shape
    when more than one requirement retires the same constraint, same as
    `depends_on`'s own list form - crashed with `TypeError: unhashable
    type: 'list'` instead of being checked. A list is valid now, each id in
    it is judged on its own (a dangling one named without a good neighbor
    hiding it or being flagged itself), and a list item that isn't an id
    string at all is named too, rather than crashing the `in ids` check
    that follows it."""
    reqs = [{"id": rid} for rid in ("T-1", "T-2")] + [
        {"id": "T-3", "superseded_by": ["T-1", "T-9"]},   # one dangling
        {"id": "T-4", "superseded_by": ["T-1", "T-2"]},   # fully valid
        {"id": "T-5", "superseded_by": ["T-1"]},          # single-item list
        {"id": "T-6", "superseded_by": [["T-1"]]},        # not an id at all
        {"id": "T-7", "superseded_by": "T-2"},            # still-scalar
        {"id": "T-8", "superseded_by": "T-9"},            # still-scalar, dangling
        {"id": "T-10", "superseded_by": ["T-1", "T-10"]}, # self-reference in a list
    ]
    dangling = reqtrace.dangling_references(reqs, {r["id"] for r in reqs})

    def named(rid, rest):
        return f"{rid:<8} superseded_by: {rest}" in dangling

    ok(named("T-3", "T-9 — no such requirement"), f"dangling id in a list: {dangling}")
    ok(not any(d.startswith("T-4") for d in dangling), f"fully valid list: {dangling}")
    ok(not any(d.startswith("T-5") for d in dangling), f"single-item list: {dangling}")
    ok(any(d.startswith("T-6") and "expected one id, got a list" in d
           for d in dangling),
       f"a non-id list item is named, not a crash: {dangling}")
    ok(not any(d.startswith("T-7") for d in dangling), f"scalar still valid: {dangling}")
    ok(named("T-8", "T-9 — no such requirement"), f"scalar still dangling: {dangling}")
    ok(named("T-10", "T-10 — a requirement cannot override itself"),
       f"self-reference inside a list is still caught: {dangling}")


def test_unscanned_code_paths():
    """#1188: a project whose code sat outside SCAN_DIRS could never trace."""
    kept, reqtrace.SCAN_DIRS = reqtrace.SCAN_DIRS, ["panel", "probe/main", "tools", "netscout/netscout", "mcp"]
    try:
        _unscanned_cases()
    finally:
        reqtrace.SCAN_DIRS = kept


def _unscanned_cases():
    ok(reqtrace.unscanned_code_paths("probe/, tools/x.py, netscout/, mcp/") == [],
       "a path holding a scan root, or under one, is reached")
    ok(reqtrace.unscanned_code_paths("elsewhere/, panel/sub/, top.py") == ["elsewhere", "top.py"],
       "a path no scan root reaches is named")
    ok(reqtrace.unscanned_code_paths("none yet, as in a/b/c") == [], "none yet claims nothing")
    ok(reqtrace.unscanned_code_paths(None) == [], "no code: is not a crash")


def test_scan_reaches_config_and_markdown():
    """#436: .csv, sdkconfig.* fragments and Markdown carried markers nothing
    opened; in Markdown only an HTML comment is a marker, prose naming an id is not."""
    d, m = tree(), "@" + "req"  # split, or the real scan reads these fixtures as markers
    files = {
        "partitions.esp32-4mb.csv": f"# {m} T-1\nnvs, data, nvs, , 0x6000,\n",
        "sdkconfig.defaults.esp32s3": f"# {m} T-2\nCONFIG_X=y\n",
        "README.md": f"# Title\n<!-- {m} T-3 -->\nProse naming it: {m} T-4\n"
                     f"<!-- {m} T-5 begin -->\nbody\n<!-- {m} end -->\n",
    }
    for name, text in files.items():
        (d / name).write_text(text)
        ok(reqtrace.scannable(d / name), f"{name} is opened by the scan")
    found = {name: [x[:3] for x in reqtrace.file_markers(d / name)]
             for name in files}
    ok(found["partitions.esp32-4mb.csv"] == [("T-1", 1, "point")], f"csv: {found}")
    ok(found["sdkconfig.defaults.esp32s3"] == [("T-2", 1, "point")], f"sdkconfig: {found}")
    ok(found["README.md"] == [("T-3", 2, "point"), ("T-5", 4, "region")],
       f"md: comment markers only, prose ignored: {found}")
    (d / "chain.ts").write_text(f"/* two ids. {m} T-6 {m} T-7 */\n")
    ok([x[0] for x in reqtrace.file_markers(d / "chain.ts")] == ["T-6", "T-7"],
       "every id of a chained marker traces, not only the last")


def test_scan_reaches_build_files():
    """#1320: CMakeLists.txt, .cmake, .jsx, .cjs and Dockerfile.* carried markers nothing opened."""
    root, marker = tree(), "@" + "req"
    for name in ("CMakeLists.txt", "lv.cmake", "Page.jsx", "shot.cjs", "Dockerfile.lab", "Dockerfile"):
        (root / name).write_text(f"# {marker} T-1\n")
        ok(reqtrace.scannable(root / name), f"{name} is opened by the scan")
    (root / "notes.txt").write_text(f"# {marker} T-1\n")
    ok(not reqtrace.scannable(root / "notes.txt"), "a plain .txt stays outside the scan")


def test_vendored_copy_is_not_stray():
    """A pinned copy of another repository's code (`vendored:`) carries that repository's markers: not stray here."""
    import subprocess
    root, marker = tree(), "@" + "req"
    (root / "src").mkdir()
    (root / "vendor" / "tools").mkdir(parents=True)
    (root / "src" / "a.ts").write_text(f"// {marker} T-1\n")
    (root / "vendor" / "tools" / "b.js").write_text(f"// {marker} T-2\n")
    (root / "loose.js").write_text(f"// {marker} T-3\n")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    kept = reqtrace.ROOT, reqtrace.SCAN_DIRS, reqtrace.VENDORED
    try:
        reqtrace.ROOT, reqtrace.SCAN_DIRS = root, ["src"]
        reqtrace.VENDORED = ()
        ok({s[0] for s in reqtrace.stray_markers()} == {"vendor/tools/b.js", "loose.js"}, "without vendored: both are stray")
        reqtrace.VENDORED = ("vendor/",)
        ok([s[0] for s in reqtrace.stray_markers()] == ["loose.js"], "vendored: the copy is left to its own register")
    finally:
        reqtrace.ROOT, reqtrace.SCAN_DIRS, reqtrace.VENDORED = kept


def test_register_shape():
    messy = ROOT_HEAD + """requirements:

  # leads T-10

  - id: T-10
    status: done
    title: >
      Tenth, folded
      over two lines
    text: requirements/T-10.md
    depends_on:
      - T-2
      - T-1
    kind: constraint
    projects: all
    serves:
      - why

  - id: T-2
    text: requirements/T-2.md
    projects: [one]
    kind: capability
    title: "Second: quoted"
    status: next
    costs: {a: 1,
      b: 2}
  - id: T-1
    text: requirements/T-1.md
    projects: [one]
    kind: capability
    title: First
    status: next
"""
    tidy = register_format.normalise(messy)
    ids = [line.split(":")[1].strip() for line in tidy.splitlines() if line.startswith("  - id:")]
    ok(ids == ["T-1", "T-2", "T-10"], f"natural order, T-2 before T-10: {ids}")
    ok(register_format.normalise(tidy) == tidy, "normalising twice changes nothing")
    ok("    depends_on: [T-2, T-1]\n" in tidy and "    serves: [why]\n" in tidy
       and "    projects: all\n" in tidy, "lists on one line, `all` stays a word")
    ok("    title: Tenth, folded over two lines\n    status: done\n" in tidy, "title first, folded to one line")
    ok("  # leads T-10\n  - id: T-10" in tidy, "a comment travels with the entry after it")
    ok("    title: \"Second: quoted\"" in tidy and "    costs: {a: 1,\n      b: 2}\n" in tidy,
       "quoting kept, a multi-line map untouched")
    ok("\n\n  - id: T-1\n" in tidy and "\n\n  - id: T-2\n" in tidy and "\n\n  # leads T-10\n" in tidy,
       "one blank line before each entry, or its comment")
    ok(reqtrace.parse_entries(tidy)[0] == sorted(reqtrace.parse_entries(messy)[0], key=lambda item: register_format.natural_key(item["id"])),
       "same entries, same values, only the order differs")
    addition = "\n  - id: T-3\n    title: Added\n    status: next\n    text: requirements/T-3.md\n"
    grown = register_format.normalise(tidy + addition)
    ok(set(tidy.splitlines()) <= set(grown.splitlines()), "adding an entry changes none of the others' lines")
    try:
        register_format.normalise(messy + "  - id: T-1\n    title: again\n")
        ok(False, "a duplicate id is refused")
    except register_format.FormatError:
        ok(True, "a duplicate id is refused")
    entry = "  - id: T-%d\n    title: Added\n    status: next\n    text: requirements/T-%d.md\n"
    merged, conflicts = register_format.merge_sides(messy, messy.replace("title: First", "title: First, renamed"), messy + "\n" + entry % (5, 5))
    ok(conflicts == 0 and "T-5" in merged, "a side in the old shape and one in the new merge by entry, not by line")
    real = reqtrace.REG.read_text()
    tree_prose = {path.resolve(): path.read_text() for path in (reqtrace.ROOT / "requirements").glob("*.md")}
    ok(not reqsplit.split_file(reqtrace.REG, real, tree_prose)[1], "reqsplit apply rewrites nothing on this tree")
    ok(register_format.normalise(real) == real, "requirements.yml is normalised: python3 tools/register_format.py write")
    ok(real[:real.index("\nmeta:")].count("\n") <= 15, "the header stays short: vocabulary lives in requirements/FIELDS.md")


def test_shared_register_rules():
    """An own done entry and a shared one naming this repository must trace here; a shared one naming another
    repository need not; `repositories:` belongs to shared entries and names known repositories."""
    kept = reqtrace.REPOSITORY, reqtrace.IS_SHARED, reqtrace.TRACES_CODE, reqtrace.load_block
    reqtrace.REPOSITORY, reqtrace.IS_SHARED, reqtrace.TRACES_CODE = "lumilang-ha", False, True
    reqtrace.load_block = lambda name: {"lumilang-ha": {}, "lumilang-engine": {}} if name == "repositories" else {}
    try:
        own = {"id": "A-1", "status": "done"}
        mine = {"id": "B-1", "status": "gap", "_shared": True, "repositories": ["lumilang-ha"]}
        theirs = {"id": "B-2", "status": "done", "_shared": True, "repositories": ["lumilang-engine"]}
        later = {"id": "B-3", "status": "next", "_shared": True, "repositories": ["lumilang-ha"]}
        ok(reqtrace.must_trace(own) and reqtrace.must_trace(mine), "own done and shared naming us must trace")
        ok(not reqtrace.must_trace(theirs) and not reqtrace.must_trace(later), "shared naming another, or next, need not")
        faults = reqtrace.repository_faults([dict(own, repositories=["lumilang-ha"]), mine,
                                             {"id": "B-4", "status": "next", "_shared": True},
                                             {"id": "B-5", "status": "next", "_shared": True, "repositories": ["nowhere"]}])
        ok(len(faults) == 3 and "A-1" in faults[0] and "B-4" in faults[1] and "B-5" in faults[2],
           f"own repositories, a shared entry without one and an unknown repository are refused: {faults}")
        reqtrace.TRACES_CODE = False
        ok(not reqtrace.must_trace(own), "a register whose code lives elsewhere traces nothing itself")
    finally:
        reqtrace.REPOSITORY, reqtrace.IS_SHARED, reqtrace.TRACES_CODE, reqtrace.load_block = kept


def test_contract_numbers():
    """contracts/: the numbers, the releases and the vectors hold the rules, and nothing is taken back since main (contracts.py)."""
    tool = [sys.executable, str(Path(__file__).resolve().parent / "contracts.py")]
    for args in (["selftest"], ["check"], ["check", "--base", "origin/main"]):
        done = subprocess.run([*tool, *args], capture_output=True, text=True)
        ok(done.returncode == 0, f"contracts.py {' '.join(args)}: {done.stdout}{done.stderr}")


def main():
    test_shared_register_rules()
    test_split_and_prove()
    test_split_ignores_blank_spacing()
    test_include_cycle_and_faults()
    test_prose_reader_refuses_silent_loss()
    test_accepts_reads_as_a_list()
    test_block_scalar_accepts_refused_clearly()
    test_accepts_shape_guards_every_reader()
    test_wrapped_item_not_mistaken_for_a_mapping()
    test_lessons()
    test_dangling_references_handles_a_list_superseded_by()
    test_unscanned_code_paths()
    test_scan_reaches_config_and_markdown()
    test_vendored_copy_is_not_stray()
    test_scan_reaches_build_files()
    test_register_shape()
    test_contract_numbers()
    print(f"ok — {checks} checks")


if __name__ == "__main__":
    main()
