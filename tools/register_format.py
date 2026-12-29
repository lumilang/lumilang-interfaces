#!/usr/bin/env python3
"""register_format - the one shape requirements.yml's entries are written in (REG-1).

    python3 tools/register_format.py check            exit 1 if the register is not normalised
    python3 tools/register_format.py write            rewrite it normalised
    python3 tools/register_format.py dump [FILE]      the whole register as canonical JSON
    python3 tools/register_format.py resolve    inside a merge or rebase that conflicts on the
                                                register: normalise all three sides, merge again

Entries sorted by id (natural order inside a prefix family), one key order,
lists on one line, one blank line between entries, so an entry added or edited
touches only its own lines. Header, meta, projects, trees and drivers stay as
written. Values are read back through the same blanking `reqtrace` applies, so
the meaning never moves.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

import regroot

ROOT = regroot.ROOT
KEY_ORDER = ("id", "title", "status", "kind", "projects", "repositories", "serves", "depends_on",
             "superseded_by", "issue", "hypothesis", "provisional", "glass", "costs",
             "retire", "need", "accepts", "note", "text")
LIST_KEYS = ("projects", "repositories", "serves", "depends_on", "superseded_by")
ENTRY_START = "  - id:"
KEY_LINE = re.compile(r"^    ([A-Za-z_][\w-]*):(.*)$")
SAFE_PLAIN = re.compile(r"^[A-Za-z0-9_./(][^#]*$")
SAFE_FLOW_ITEM = re.compile(r"^[A-Za-z0-9_./][\w./-]*$")
_Loader = getattr(yaml, "CBaseLoader", yaml.BaseLoader)


class FormatError(Exception):
    pass


def natural_key(entry_id):
    return [(part, 0) if not part.isdigit() else ("", int(part))
            for part in re.findall(r"\d+|\D+", entry_id)]


def _scalar(text, in_list=False):
    """A plain scalar when YAML reads it back unchanged, else double-quoted."""
    if in_list:
        plain = SAFE_FLOW_ITEM.match(text)
    else:
        plain = SAFE_PLAIN.match(text) and not text.endswith((" ", ":")) and ": " not in text and " #" not in text
    if plain:
        return text
    return json.dumps(text, ensure_ascii=False)


def _read_value(key, block_lines):
    """The value of one key block, read as the register reader reads it."""
    text = re.sub(r"(?m)^\s*#.*$", "", "\n".join(block_lines))
    value = yaml.load(text, Loader=_Loader)[key]
    if isinstance(value, str):
        return " ".join(value.split())
    return [" ".join(item.split()) for item in value]


def _render_block(key, block_lines):
    if key in LIST_KEYS:
        value = _read_value(key, block_lines)
        if isinstance(value, str):
            return [f"    {key}: {_scalar(value)}"]
        return [f"    {key}: [" + ", ".join(_scalar(item, in_list=True) for item in value) + "]"]
    if key in ("title", "id", "status", "kind", "text", "issue") and len(block_lines) > 1:
        return [f"    {key}: {_scalar(_read_value(key, block_lines))}"]
    return [line.rstrip() for line in block_lines]


def _split_entry(entry_lines):
    """[(key, lines)] of an entry whose first line is the `- id:` line."""
    blocks = [("id", [entry_lines[0].replace(ENTRY_START, "    id:", 1)])]
    for line in entry_lines[1:]:
        found = KEY_LINE.match(line)
        if found and not line.startswith("     "):
            blocks.append((found.group(1), [line]))
        else:
            blocks[-1][1].append(line)
    for _, lines in blocks:
        while lines and not lines[-1].strip():
            lines.pop()
    return blocks


def _render_entry(entry_lines):
    blocks = _split_entry(entry_lines)
    names = [key for key, _ in blocks]
    if len(set(names)) != len(names):
        raise FormatError(f"{blocks[0][1][0].strip()}: a key appears twice")
    by_key = dict(blocks)
    unknown = sorted(set(by_key) - set(KEY_ORDER))
    order = [key for key in KEY_ORDER[:-1] if key in by_key] + unknown + [key for key in KEY_ORDER[-1:] if key in by_key]
    out = []
    for key in order:
        out += _render_block(key, by_key[key])
    out[0] = ENTRY_START + out[0][len("    id:"):]
    return out


def _entries(lines):
    """[(id, comment lines before it, entry lines)] and the lines after the last entry."""
    entries, pending, current, tail = [], [], None, []
    for index, line in enumerate(lines):
        if line.startswith(ENTRY_START):
            current = [line]
            entries.append((line.split(":", 1)[1].strip(), pending, current))
            pending = []
        elif line and not line[0].isspace() and not line.startswith("#"):
            tail = lines[index:]
            break
        elif line.startswith("  #") and _comment_leads(lines, index):
            pending.append(line)
        elif pending and not line.strip():
            pending.append(line)
        elif current is not None:
            current.append(line)
    return entries, tail


def _comment_leads(lines, index):
    """Does the comment run starting here lead straight into an entry?"""
    while index < len(lines) and (lines[index].startswith("  #") or not lines[index].strip()):
        index += 1
    return index < len(lines) and lines[index].startswith(ENTRY_START)


def normalise(text):
    lines = text.split("\n")
    if "requirements:" not in lines:
        return text
    start = lines.index("requirements:") + 1
    entries, tail = _entries(lines[start:])
    ids = [entry_id for entry_id, _, _ in entries]
    if len(set(ids)) != len(ids):
        raise FormatError("duplicate ids: " + ", ".join(sorted({one for one in ids if ids.count(one) > 1})))
    out = lines[:start]
    for _entry_id, comments, entry_lines in sorted(entries, key=lambda entry: natural_key(entry[0])):
        while comments and not comments[-1].strip():
            comments.pop()
        out += [""] + [comment.rstrip() for comment in comments] + _render_entry(entry_lines)
    if tail:
        out += [""] + tail
    return "\n".join(out).rstrip("\n") + "\n"


def merge_sides(base, ours, theirs):
    """(merged text, conflict count): the three sides normalised first, so a register still written
    in the old shape merges with one in the new."""
    with tempfile.TemporaryDirectory() as folder:
        paths = []
        for name, text in (("ours", ours), ("base", base), ("theirs", theirs)):
            paths.append(Path(folder) / name)
            paths[-1].write_text(normalise(text))
        run = subprocess.run(["git", "merge-file", "-p", *map(str, paths)], capture_output=True, text=True)
    return run.stdout, max(run.returncode, 0)


def resolve(path):
    """Replace a conflicted register with the merge of the index's three stages."""
    stages = [subprocess.run(["git", "show", f":{stage}:{path.name}"], capture_output=True, text=True,
                             cwd=path.parent, check=True).stdout for stage in (1, 2, 3)]
    merged, conflicts = merge_sides(*stages)
    path.write_text(merged)
    print(f"{path.name}: {conflicts} conflict(s) left" + (" - keep both sides of a pure addition, then `write`" if conflicts else ""))
    return 1 if conflicts else 0


def canonical_dump(path):
    """Everything the register says, order-free, as JSON text: the file's blocks and each entry
    by id, with its prose folded in."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import reqtrace
    requirements = reqtrace.load_register(path)
    document = yaml.load(Path(path).read_text(), Loader=reqtrace._RegisterLoader) or {}
    blocks = {name: reqtrace.collapse_whitespace(document.get(name) or {})
              for name in ("meta", "projects", "trees", "drivers")}
    return json.dumps({"blocks": blocks, "requirements": {item["id"]: item for item in requirements},
                       "faults": sorted(reqtrace.FAULTS)}, indent=1, sort_keys=True, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "write", "dump", "resolve"))
    parser.add_argument("file", nargs="?", default=None)
    args = parser.parse_args()
    if args.file is None and args.command in ("check", "write"):
        # the root register and every file of a folder it `include:`s, each held to the one shape
        root = ROOT / "requirements.yml"
        files = [root]
        for one in [one for one in (yaml.safe_load(root.read_text()).get("include") or []) if str(one).endswith("/")]:
            members, problems = regroot.folder_files(ROOT, str(one))
            for problem in problems:
                print(f"requirements.yml: include: {problem}")
            if problems:
                return 1
            files += members
        return max(run_one(args.command, member) for member in files)
    return run_one(args.command, Path(args.file or ROOT / "requirements.yml"))


def run_one(command, path):
    if command == "resolve":
        return resolve(path)
    if command == "dump":
        print(canonical_dump(path))
        return 0
    text = path.read_text()
    try:
        new = normalise(text)
    except FormatError as error:
        print(f"{path.name}: {error}")
        return 1
    if command == "write":
        if new != text:
            path.write_text(new)
        return 0
    if new != text:
        print(f"{path.name} is not normalised: run python3 tools/register_format.py write")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
