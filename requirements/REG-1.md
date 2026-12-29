# REG-1 — The register is short to read and deep to open

## need

`requirements.yml` is what every agent reads first, and by 2026-09 it was ten
thousand lines, three quarters `need` and `note` prose that matters only to
whoever works that entry.  So
the file is split by what a reader is doing: the register keeps per entry the
metadata the tools read and the title; the argument (`need`), contract
(`accepts`) and `note` live in `requirements/<ID>.md`, linked by `text:` and
opened when that entry is the work, and `reqtrace show <ID>` folds it back in.
A register file may `include:` child files, and incident records live in `lessons/`.

The split is performed by `tools/reqsplit.py` and never by hand: it refuses to
write unless the register it produces loads to the same requirements, with the
same value in every field (the file is id-sorted, so its order carries nothing),
which also lands a branch
written before the split.

## accepts

- an entry's `need`, `accepts` and `note` live in the markdown file its `text:` names, and `reqtrace show <ID>` renders them inline with the entry; the register itself keeps only metadata and title
- `accepts` is read back as a list of criteria, not folded into one string like `need`/`note` - a criterion that wraps across lines, in the register or in the file, is one item either way, not one item per physical line
- a register file may name child register files in `include:`; their requirements load as if written in the root, and `reqtrace check` refuses an include that cycles or does not resolve, by name
- an `include:` that ends in `/` names a folder, spelled plainly and under `requirements/`, where the leak check reads register text (`requirements/entries/`: relative, no `./`, `//`, `..`, no symlink, inside the repository; `regroot.folder_fault` is the one rule `reqtrace`, `register_format`, `reqidcheck` and, through the loader, `leakcheck` all use): every `*.yml` in it, by name, is a register file whose entries load after the root's, so a new entry is a new file and two branches adding entries share no line; `reqtrace check` fails on a folder that is missing or holds no `.yml`, on an entry without an id, on an id defined in two files, a file in it that is not a plain `*.yml` (`.yaml`, `.YML`, a name with a line break, a nested folder, a symlink; `README.md` is allowed), and on two folders or two files that differ only in case, and on a file whose shape `register_format.py` would change; `reqidcheck` reads those files exactly as it reads `requirements.yml` (the ids a branch adds, the other registers' ids and open pull requests' additions), and a folder it cannot list whole (GitHub cuts a listing at 1,000 files), or a git command that fails, is "could not check", never "none"; a pull request that first introduces a folder is invisible to the other registers' checks until it merges, so a register adds its first folder only after every register repository's pin carries this check (`tools/test_includefolder.py`)
- `reqtrace check` fails on a `text:` that does not resolve, a prose file no entry links, a prose file whose heading names another entry or title, and a section it does not know
- `tools/reqsplit.py apply` moves inline `need`/`accepts`/`note` into the prose files and refuses to write unless the result loads to the same requirements with the same field values; on an unchanged tree it rewrites no file, however its blank lines are spaced (`tools/test_reqtrace.py`)
- `requirements.yml` keeps a header of at most 15 lines (the field vocabulary is `requirements/FIELDS.md`) and its entries sorted by id, one key order, lists on one line, one blank line apart, so an added or edited entry touches only its own lines; `reqtrace check` fails otherwise, `tools/register_format.py write` and `reqsplit.py apply` restore it
- an incident record lives in `lessons/<slug>.md`, names the requirements it produced in its header, `reqtrace check` refuses one naming a requirement that does not exist, and `reqtrace show <ID>` lists the lessons naming that entry
- `requirements.yml` is strictly valid YAML, read by PyYAML through a small line-tracking `BaseLoader` subclass in `reqtrace.py`; a reader needs PyYAML, which every tinylab installs into its shared pylib the same way it installs `jsonschema`
- the decision log is read the same way: `decisions/` holds one `DEC-<n>.md` per decision (id never reused, rule within 20 words, body within 150) and a generated `INDEX.md` of the live rules, history apart; `tools/decisions.py check` refuses a dangling or looping `superseded_by`, an unknown requirement id or a stale index, and `new` touches no other file

## note

The split is mechanical and one-to-one on purpose. Which entries are
lessons rather than requirements - HW-15 and two lab entries read as
incident history with a contract inside - is a judgement, taken
afterwards entry by entry with evidence, not inside a ten-thousand-line
restructuring. The one difference the tool accepts is a prose line
beginning with `#`, which the inline reader had dropped as a comment
and the prose reader keeps; PLG-12's `need` gets a sentence back.
PLG-14 stays in the root file because plugin/plugc.py reads its
`costs:` map from the text of that file rather than through the
loader.
