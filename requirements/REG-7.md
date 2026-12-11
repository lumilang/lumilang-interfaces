# REG-7 — Third-party source is fetched at a pinned commit, not committed; a committed copy needs a recorded decision that fetching cannot work

## need

The owner decided on 2026-09-11 to stop vendoring dependencies and use a package manager, since we cannot take ownership of every dependency, and on 2026-09-14 that vendoring must be an explicit decision, not convenience. A committed copy is ownership taken silently: no record of what changed against which upstream revision, no route for a fix to leave the tree or an upstream fix to reach it. The tree had four: `panel/main/jsmn/jsmn.h` and `plugin/plugins/calculator-wasm/third_party/printf/`, unmodified; `plugin/plugins/json-stream/third_party/jsonsl/`, with two upstream bugs fixed in place; and `panel/components/esp_lcd_qemu_rgb/`, called byte-identical without diffing while dropping a local patch (LAB-17), so a copy is diffed against its claimed upstream commit before removal (`research/dependency-vendoring-analysis.md`).

Mechanisms: the ESP-IDF Component Manager; otherwise a pin (`deps/<lib>.json`: url, full commit, patches) read by `tools/fetchdep.cmake` or `tools/fetchdep.py`. A change to upstream is a patch over the pristine fetch or a fork by URL and commit, never an edit to a copy.

## accepts

- `python3 tools/vendorcheck.py check`, run in CI's `validate` job, fails on a tracked file inside a `third_party`/`vendor`/`external`-style directory, a `LICENSE`/`COPYING`/`NOTICE` file below the repository root, or a source file carrying third-party licence grant wording (MIT, BSD, Apache, GPL/LGPL, MPL), unless the path is under an entry in `tools/vendor-allowlist.yml`
- every allowlist entry names a decision record, a `requirements/` or `research/` document in the tree that names the path and states why fetching at a pin cannot work for that copy; the checker holds the record to existing and naming the path, review holds it to the reason
- convenience, size, an unmodified copy or a quicker build are not reasons, because a pin fetches exactly those
- an allowlist entry whose path holds no tracked file fails, so a removed copy leaves no open slot
- `python3 tools/vendorcheck.py selftest` shows each case above caught on a scratch repository

## note

What the checker cannot see: a copy with its licence header stripped, a
function or block pasted into a project file, a licence stated only in a
README or a URL, and a directory under an ordinary name with no licence file
in it. Review still reads for those. `*.patch` files are not scanned (a patch
hunk is the sanctioned form of upstream code), nor is a top-level `LICENSE`
for the project itself, nor prose (`requirements/`, `research/`, `lessons/`),
which quotes.
