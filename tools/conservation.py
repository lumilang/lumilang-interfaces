#!/usr/bin/env python3
"""conservation - no requirement was lost when display-fleet's register was split across the LumiLang registers.

The manifest (`manifest.json` in private-requirements, since it names private ids) lists every id of the source
register with the one target that holds it - a repository's own register, lumilang-interfaces,
private-requirements, or display-fleet for the parts not yet extracted - the hash of its renamed source entry,
the hash it has in its target at the split, and the reason for every difference.

    conservation.py check --manifest M NAME=DIR ...   [--source DIR] [--display-fleet DIR] [--ids-only] [--now]
    conservation.py ci [--private DIR]

`ci` reads the manifest from private-requirements (cloned with LUMILANG_READ_TOKEN unless --private names a
checkout), fetches every target register at the commit the manifest records for the split and checks the text,
then fetches each default branch and checks that every id is still in exactly its target.

Each NAME=DIR is a target register checkout (its requirements.yml and requirements/). The check fails unless every
manifest id is in exactly its target, in no other, none is missing, the counts per target sum to the source count,
and, without --ids-only, every entry's hash equals the manifest's (a different one is listed). --source re-derives
the source hashes from the renamed source register and --display-fleet the hashes of the entries that stay there,
so the manifest itself is checked. Ids a target added after the split are counted, never a fault.

An entry's `after_split` lists what happened to it since, in order: {"action": "moved", "to": REGISTER, "reason"},
{"action": "removed", "reason"} or {"action": "merged", "into": ID, "reason"}. `--now` (and `ci` on main) checks
each id against that history: a moved id is in its new register only, a removed or merged one is in none, a
merged one's survivor is held somewhere, and every event names its reason; the counts then add up to the source
count with removed and merged ids as their own rows.
Exit 0 conserved, 1 not, 2 an input could not be read.
@req REG-1
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import reqtrace

FIELDS_LEFT_OUT = ("text", "_shared")


def entry_hash(entry):
    """sha256 of an entry as the register reader loads it: metadata and need, accepts, note; not its file path."""
    kept = {k: v for k, v in sorted(entry.items()) if k not in FIELDS_LEFT_OUT}
    return hashlib.sha256(json.dumps(kept, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load(directory):
    """{id: entry} of one register checkout, or raise SystemExit(2) when it cannot be read."""
    path = Path(directory) / "requirements.yml"
    if not path.is_file():
        print(f"conservation: {path}: no register", file=sys.stderr)
        raise SystemExit(2)
    entries = reqtrace.load_register(path, _stack=[])
    return {e["id"]: e for e in entries}


ACTIONS = {"moved": "to", "removed": None, "merged": "into"}


def history_faults(rid, item, entries):
    """Why an entry's after_split history is malformed: an unknown action, a missing field or reason."""
    out = []
    for event in item.get("after_split", []):
        action = event.get("action")
        if action not in ACTIONS:
            out.append(f"{rid}: after_split action {action!r} is none of {', '.join(ACTIONS)}")
            continue
        if not str(event.get("reason", "")).strip():
            out.append(f"{rid}: {action} with no reason")
        field = ACTIONS[action]
        if field and not event.get(field):
            out.append(f"{rid}: {action} names no {field!r}")
        if action == "merged" and event.get("into") == rid:
            out.append(f"{rid}: merged into itself")
    return out


def now_target(item):
    """Where an entry is held after its history: a register name, or "removed" or "merged"."""
    target = item["target"]
    for event in item.get("after_split", []):
        action = event.get("action")
        target = event.get("to") if action == "moved" else action if action in ACTIONS else target
    return target


def survivor(rid, entries, seen=()):
    """The id a merged entry ends in, following merges; None when the chain ends in a removal or loops."""
    item = entries.get(rid)
    if item is None:
        return rid  # an id added after the split
    state = now_target(item)
    if state == "removed" or rid in seen:
        return None
    if state != "merged":
        return rid
    into = [e["into"] for e in item.get("after_split", []) if e.get("action") == "merged"][-1]
    return survivor(into, entries, (*seen, rid))


def check(manifest, registers, source=None, display_fleet=None, ids_only=False, now=False, at_split=()):
    """Fault lines, and the count per target. `now` applies each entry's after_split history; a register named in
    `at_split` is read at its split because the split has not landed, so an id that left it since is not a fault
    for still being there, while its new place is checked as always."""
    out = []
    entries = manifest["entries"]
    loaded = {name: load(directory) for name, directory in registers.items()}
    if display_fleet:
        loaded["display-fleet"] = load(display_fleet)
    where = {}
    for name, table in loaded.items():
        for rid in table:
            where.setdefault(rid, []).append(name)
    counts = {}
    for rid, item in entries.items():
        out += history_faults(rid, item, entries)
        target = now_target(item) if now else item["target"]
        counts[target] = counts.get(target, 0) + 1
        if target in ("removed", "merged"):
            held = sorted(name for name in where.get(rid, []) if name != "display-fleet" and name not in at_split)
            if held:
                out.append(f"{rid}: {target} since the split, still in {', '.join(held)}")
            if target == "merged":
                end = survivor(rid, entries)
                if end is None:
                    out.append(f"{rid}: merged into a chain that ends in a removal or loops")
                elif end in entries and now_target(entries[end]) in loaded and end not in where:
                    out.append(f"{rid}: merged into {end}, which no register holds")
            continue
        found = [name for name in where.get(rid, []) if (name != "display-fleet" or target == "display-fleet")
                 and (name == target or name not in at_split or not item.get("after_split"))]
        if target in loaded and target not in found:
            out.append(f"{rid}: missing from {target}")
        others = sorted(set(found) - {target})
        if others:
            out.append(f"{rid}: belongs to {target}, also in {', '.join(others)}")
        if target in loaded and target in found and not ids_only and not now:
            if entry_hash(loaded[target][rid]) != item["target_sha"]:
                out.append(f"{rid}: its text or metadata in {target} differs from the split")
            if item["target_sha"] != item["source_sha"] and not item.get("changes"):
                out.append(f"{rid}: differs from its source with no reason in the manifest")
    if source:
        renamed = load(source)
        for rid, item in entries.items():
            if item["target"] == "display-fleet":
                continue
            if rid not in renamed:
                out.append(f"{rid}: not in the renamed source")
            elif entry_hash(renamed[rid]) != item["source_sha"]:
                out.append(f"{rid}: the manifest's source hash is not the renamed source's")
    if set(renamed if source else ()) - set(entries):
        out.append(f"source ids missing from the manifest: {', '.join(sorted(set(renamed) - set(entries)))}")
    if sum(counts.values()) != manifest["count"]:
        out.append(f"targets hold {sum(counts.values())} ids, the source {manifest['count']}")
    added = {name: len(set(table) - set(entries)) for name, table in loaded.items()}
    return out, counts, added


def fetch(repository, ref, into):
    """One register's requirements.yml and requirements/ at `ref`, read with LUMILANG_READ_TOKEN."""
    token = os.environ.get("LUMILANG_READ_TOKEN")
    if not token:
        print("conservation: LUMILANG_READ_TOKEN is empty; every register is private", file=sys.stderr)
        raise SystemExit(2)
    helper = f"!f() {{ echo username=x-access-token; echo password={token}; }}; f"
    into.mkdir(parents=True)
    for args in (["init", "-q"], ["-c", "credential.helper=", "-c", f"credential.helper={helper}", "fetch", "-q", "--depth", "1",
                                  f"https://github.com/lumilang/{repository}.git", ref],
                 ["checkout", "-q", "FETCH_HEAD", "--", "requirements.yml", "requirements"]):
        done = subprocess.run(["git", "-C", str(into), *args], capture_output=True, text=True)
        if done.returncode:
            print(f"conservation: {repository} at {ref}: {(done.stderr.strip().splitlines() or ['git failed'])[-1]}",
                  file=sys.stderr)
            raise SystemExit(2)
    return str(into)


def on_main(repository, ref, into):
    """Is the split's commit an ancestor of the repository's main? Read with the commit graph only."""
    token = os.environ.get("LUMILANG_READ_TOKEN", "")
    helper = f"!f() {{ echo username=x-access-token; echo password={token}; }}; f"
    into.mkdir(parents=True)
    steps = (["init", "-q"], ["-c", "credential.helper=", "-c", f"credential.helper={helper}", "fetch", "-q", "--filter=blob:none",
                              f"https://github.com/lumilang/{repository}.git", "main"],
             ["merge-base", "--is-ancestor", ref, "FETCH_HEAD"])
    for args in steps:
        done = subprocess.run(["git", "-C", str(into), *args], capture_output=True, text=True)
        if done.returncode:
            return False
    return True


def run_ci(private):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if not private:
            private = fetch("private-requirements", "main", tmp / "private")
        manifest = json.loads((Path(private) / "manifest.json").read_text())
        refs = manifest["split_refs"]
        verdict = 0
        landed = {r for r in refs if on_main(r, refs[r], tmp / "history" / r)}
        for r in sorted(set(refs) - landed):
            print(f"{r}: its split {refs[r][:10]} is not on main yet; checked at the split, not on main")
        # Registers an entry moved to after the split (one extracted later, such as private-server), read on main.
        later = sorted({now_target(item) for item in manifest["entries"].values()} - set(refs) -
                       {"removed", "merged", "display-fleet"})
        for label, ref_of, ids_only in (("at the split", lambda r: refs[r], False), ("on main", lambda r: "main", True)):
            names = refs if label == "at the split" else [*landed, *later]
            registers = {r: fetch(r, ref_of(r), tmp / label.replace(" ", "-") / r) for r in names}
            if label == "on main":  # a register whose split has not landed is still read at its split
                registers.update({r: str(tmp / "at-the-split" / r) for r in set(refs) - landed})
            found, counts, _added = check(manifest, registers, ids_only=ids_only, now=label == "on main",
                                          at_split=set(refs) - landed if label == "on main" else ())
            print(f"{label}: " + ", ".join(f"{t} {c}" for t, c in sorted(counts.items())) +
                  f"; sum {sum(counts.values())} of {manifest['count']}")
            for line in found:
                print(f"conservation: {label}: {line}")
            verdict |= bool(found)
        print("conservation: conserved" if not verdict else "conservation: NOT conserved")
        return 1 if verdict else 0


def main():
    parser = argparse.ArgumentParser(prog="conservation", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("check")
    run.add_argument("--manifest", required=True)
    run.add_argument("--source")
    run.add_argument("--display-fleet")
    run.add_argument("--ids-only", action="store_true")
    run.add_argument("--now", action="store_true", help="apply each entry's after_split history")
    run.add_argument("registers", nargs="+", metavar="NAME=DIR")
    ci = sub.add_parser("ci")
    ci.add_argument("--private")
    args = parser.parse_args()
    if args.cmd == "ci":
        sys.exit(run_ci(args.private))
    manifest = json.loads(Path(args.manifest).read_text())
    registers = dict(item.split("=", 1) for item in args.registers)
    found, counts, added = check(manifest, registers, args.source, args.display_fleet, args.ids_only, args.now)
    print(f"source: {manifest['count']} ids ({manifest['source']})")
    for target, count in sorted(counts.items()):
        note = f", {added[target]} added since the split" if added.get(target) else ""
        checked = "since the split, held nowhere" if target in ("removed", "merged") else \
            "checked" if target in registers or (target == "display-fleet" and args.display_fleet) else \
            "counted from the manifest"
        print(f"  {target:<22} {count:>5}  ({checked}{note})")
    print(f"  {'sum':<22} {sum(counts.values()):>5}")
    for line in found:
        print(f"conservation: {line}")
    print("conservation: every id is in exactly one target" + ("" if args.ids_only else ", its text as split")
          if not found else f"conservation: {len(found)} fault(s)")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
