#!/usr/bin/env python3
"""The contract numbers and what each release speaks. @req PRO-1

    python3 tools/contracts.py check [--base REF]     the files hold contracts/README.md's rules; against REF nothing is taken back
    python3 tools/contracts.py table                  write the table in contracts/README.md
    python3 tools/contracts.py selftest               the check can fail
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE, README, VECTORS = "contracts/contracts.json", "contracts/README.md", "vectors/announce.json"
START, END = "<!-- table -->\n", "<!-- /table -->"


def span(value):
    """[oldest, newest], or what a part that says nothing speaks."""
    good = isinstance(value, list) and len(value) == 2 and all(type(n) is int and n > 0 for n in value) and value[0] <= value[1]
    return value if good else [1, 1]


def faults(data, before=None):
    """What breaks the rules, a line each; `before` is the same file as it was."""
    found = []
    for name, contract in data["contracts"].items():
        if contract["numbers"] != list(range(1, len(contract["numbers"]) + 1)):
            found.append(f"{name}: its numbers are 1, 2, 3 without a gap; a number that ended stays listed")
    for side, releases in data["releases"].items():
        for release, says in releases.items():
            for name, said in says.items():
                if name == "abilities":
                    continue
                known = data["contracts"].get(name, {}).get("numbers", [])
                if span(said) != said or not set(range(said[0], said[1] + 1)) <= set(known):
                    found.append(f"{side} {release}: {name} {said} is no range of its numbers {known}")
    if before is not None:
        if data["frozen"] != before["frozen"]:
            found.append("frozen: what two parts of any age say to each other does not change")
        for name, contract in before["contracts"].items():
            if data["contracts"].get(name, {"numbers": []})["numbers"][:len(contract["numbers"])] != contract["numbers"]:
                found.append(f"{name}: a number was taken back")
        for side, releases in before["releases"].items():
            for release, says in releases.items():
                if data["releases"].get(side, {}).get(release) != says:
                    found.append(f"{side} {release}: a release is out; what it speaks does not change")
    return found


def misread(vectors):
    """Cases whose expected range is not what the rule reads."""
    return [f"{VECTORS}: {case['name']}" for case in vectors["cases"] if span(case["say"].get("home")) != case["home"]]


def table(data):
    """One row for the releases of a side that speak the same."""
    names = list(data["contracts"])
    lines = ["| Release | " + " | ".join(names) + " | adds |", "|---" * (len(names) + 2) + "|"]
    for side, releases in data["releases"].items():
        rows = []
        for release, says in releases.items():
            shown = ["–".join(map(str, dict.fromkeys(says[name]))) if name in says else "" for name in names]
            what = [*shown, ", ".join(f"`{one}`" for one in says.get("abilities", []))]
            if rows and rows[-1][1] == what:
                rows[-1][0][1:] = [release]
            else:
                rows.append([[release], what])
        lines += [f"| {side} {' … '.join(ends)} | " + " | ".join(what) + " |" for ends, what in rows]
    return "\n".join(lines) + "\n"


def with_table(text, data):
    head, rest = text.split(START, 1)
    return head + START + table(data) + END + rest.split(END, 1)[1]


def selftest():
    data = json.loads((ROOT / FILE).read_text())
    copy = lambda: json.loads(json.dumps(data))  # noqa: E731
    gap, range_, taken, frozen, changed = (copy() for _ in range(5))
    gap["contracts"]["home-panel"]["numbers"] = [1, 3]
    range_["releases"]["integration"]["v0.4.11"]["home-panel"] = [1, 9]
    taken["contracts"].pop("design-format")
    frozen["frozen"]["up/update"] = "another answer"
    changed["releases"]["integration"].pop("v0.4.11")
    added = copy()
    added["contracts"]["home-panel"]["numbers"].append(len(added["contracts"]["home-panel"]["numbers"]) + 1)
    failed = [name for name, bad in (("a gap", faults(gap)), ("a range", faults(range_)), ("a contract gone", faults(taken, data)),
                                     ("the frozen part", faults(frozen, data)), ("a release gone", faults(changed, data)),
                                     ("a vector", misread({"cases": [{"name": "x", "say": {"home": [2, 3]}, "home": [1, 1]}]}))) if not bad]
    if faults(added, data) or faults(data, data):
        failed.append("a new number is refused")
    print("contracts: " + ("the check misses " + ", ".join(failed) if failed else "the check fails where it should"))
    return bool(failed)


def check(base):
    data = json.loads((ROOT / FILE).read_text())
    before = None
    if base:
        shown = subprocess.run(["git", "-C", str(ROOT), "show", f"{base}:{FILE}"], capture_output=True, text=True)
        before = json.loads(shown.stdout) if shown.returncode == 0 else None
    found = faults(data, before) + misread(json.loads((ROOT / VECTORS).read_text()))
    text = (ROOT / README).read_text()
    if with_table(text, data) != text:
        found.append(f"{README}: the table is old: python3 tools/contracts.py table")
    print("\n".join(found) or "contracts: ok")
    return bool(found)


def main(args):
    if args[:1] == ["table"]:
        (ROOT / README).write_text(with_table((ROOT / README).read_text(), json.loads((ROOT / FILE).read_text())))
        return 0
    if args[:1] == ["selftest"]:
        return selftest()
    if args[:1] == ["check"] and (len(args) == 1 or args[1] == "--base" and len(args) == 3):
        return check(args[2] if len(args) == 3 else None)
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
