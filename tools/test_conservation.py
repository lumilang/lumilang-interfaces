#!/usr/bin/env python3
"""conservation.py fails on every way a split can lose or double a requirement, and passes a clean one."""
import copy
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conservation  # noqa: E402

HEAD = "meta:\n  project: t\n\nrequirements:\n"


def register(directory, entries):
    """Write a register of {id: need} at `directory`."""
    (directory / "requirements").mkdir(parents=True, exist_ok=True)
    body = HEAD
    for rid, need in entries.items():
        body += f"\n  - id: {rid}\n    title: Entry {rid}\n    status: next\n    kind: constraint\n" \
                f"    projects: [t]\n    text: requirements/{rid}.md\n"
        (directory / "requirements" / f"{rid}.md").write_text(
            f"# {rid} — Entry {rid}\n\n## need\n\n{need}\n\n## accepts\n\n- it holds\n")
    (directory / "requirements.yml").write_text(body)
    return directory


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        source = register(tmp / "source", {"A-1": "one", "A-2": "two", "A-3": "three"})
        first = register(tmp / "first", {"A-1": "one", "A-2": "two"})
        second = register(tmp / "second", {"A-3": "three"})
        loaded = conservation.load(source)
        manifest = {"source": "test", "count": 3, "entries": {
            rid: {"target": "first" if rid != "A-3" else "second", "source_sha": conservation.entry_hash(loaded[rid]),
                  "target_sha": conservation.entry_hash(loaded[rid]), "changes": []} for rid in loaded}}
        regs = {"first": str(first), "second": str(second)}
        bad = 0

        def case(what, faults_expected, manifest_used=manifest, registers=regs):
            nonlocal bad
            found, _counts, _added = conservation.check(manifest_used, registers, source=str(source))
            caught = bool(found)
            bad += caught != faults_expected
            print(f"{'ok  ' if caught == faults_expected else 'FAIL'} {what}: {found or 'conserved'}")

        case("a clean split", False)
        case("an id dropped from its target", True, registers={"first": str(register(tmp / "f2", {"A-1": "one"})),
                                                               "second": str(second)})
        case("an id in two targets", True, registers={"first": str(first),
                                                      "second": str(register(tmp / "s2", {"A-3": "three", "A-2": "two"}))})
        case("an entry's text changed", True, registers={"first": str(register(tmp / "f3", {"A-1": "one", "A-2": "TWO"})),
                                                         "second": str(second)})
        short = copy.deepcopy(manifest)
        del short["entries"]["A-3"]
        case("an id missing from the manifest", True, manifest_used=short)
        unexplained = copy.deepcopy(manifest)
        unexplained["entries"]["A-2"]["target_sha"] = "0" * 64
        case("a difference with no reason", True, manifest_used=unexplained)

        def later(what, faults_expected, history, registers):
            nonlocal bad
            changed = copy.deepcopy(manifest)
            for rid, events in history.items():
                changed["entries"][rid]["after_split"] = events
            found, counts, _added = conservation.check(changed, registers, now=True)
            caught = bool(found)
            bad += caught != faults_expected or sum(counts.values()) != 3
            print(f"{'ok  ' if caught == faults_expected else 'FAIL'} {what}: {found or 'conserved'} {counts}")

        only_one = register(tmp / "f4", {"A-1": "one"})
        moved_in = register(tmp / "s4", {"A-3": "three", "A-2": "two"})
        later("an entry removed with its reason", False,
              {"A-2": [{"action": "removed", "reason": "superseded by A-1"}]}, {"first": str(only_one), "second": str(second)})
        later("an entry removed with no reason", True,
              {"A-2": [{"action": "removed", "reason": " "}]}, {"first": str(only_one), "second": str(second)})
        later("an entry removed but still held", True,
              {"A-2": [{"action": "removed", "reason": "a task"}]}, regs)
        later("an entry merged into one that is held", False,
              {"A-2": [{"action": "merged", "into": "A-1", "reason": "the same property"}]},
              {"first": str(only_one), "second": str(second)})
        later("an entry merged into one that is gone", True,
              {"A-2": [{"action": "merged", "into": "A-1", "reason": "the same property"}]},
              {"first": str(register(tmp / "f5", {})), "second": str(second)})
        later("an entry merged into a removed one", True,
              {"A-2": [{"action": "merged", "into": "A-1", "reason": "x"}], "A-1": [{"action": "removed", "reason": "y"}]},
              {"first": str(register(tmp / "f6", {})), "second": str(second)})
        later("an entry moved and held in its new register", False,
              {"A-2": [{"action": "moved", "to": "second", "reason": "second builds it"}]},
              {"first": str(only_one), "second": str(moved_in)})
        later("an entry moved but still in its old register", True,
              {"A-2": [{"action": "moved", "to": "second", "reason": "second builds it"}]},
              {"first": str(first), "second": str(moved_in)})
        later("an unknown action", True, {"A-2": [{"action": "dropped", "reason": "x"}]}, regs)
        changed = copy.deepcopy(manifest)
        changed["entries"]["A-2"]["after_split"] = [{"action": "moved", "to": "second", "reason": "second builds it"}]
        found, _c, _a = conservation.check(changed, {"first": str(first), "second": str(moved_in)}, now=True,
                                           at_split={"first"})
        bad += bool(found)
        print(f"{'FAIL' if found else 'ok  '} a register read at its split still holds an id that left it: {found or 'conserved'}")
        found, _c, _a = conservation.check(changed, {"first": str(first), "second": str(second)}, now=True,
                                           at_split={"first"})
        bad += not found
        print(f"{'ok  ' if found else 'FAIL'} ... but the id's new register must hold it: {found or 'conserved'}")
        print(json.dumps({"failures": bad}))
        return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
