# REG-4 — reqtrace can tell a tested requirement from a merely-referenced one

## need

An `@req <ID>` marker means the same wherever it appears: one more site `reqtrace` counts toward "resolvable". That is not the claim "this requirement has a test", and a requirement can reach `done` on markers living entirely in production code, with nothing that would fail if the behaviour broke (`TESTING.md`: a check that cannot go red is not evidence).

The fix needs no second marker syntax: a test that verifies a requirement carries the same `@req <ID>` marker in the test file (DEV-3 makes markers multi-site). What `reqtrace` lacks is classification of scanned files as tests by the existing convention (`test_*.c`, `test_*.py`, `*_test.c`), with one exception, `plugin/host/contract/host_selftest.c`, named explicitly in its own source rather than through a looser pattern. A requirement's `done` status then needs at least one marker in a recognised test file; production-only markers are not enough, and `reqtrace check` says so by name.

## accepts

- reqtrace classifies every scanned file as a test or as production, by an explicit, auditable rule - not a guess - and the rule's exceptions (starting with plugin/host/contract/host_selftest.c) are named in reqtrace's own source, not silently absorbed into a looser pattern
- a requirement marked `done` has at least one `@req` marker inside a file reqtrace recognises as a test; one with markers only in production files fails `reqtrace check`, naming the requirement and the files its markers were found in
- a file that does not fit the recognised test-naming convention and is not a named exception is reported as unrecognised rather than silently treated as production or as a test
- the check is shown able to fail before a pass from it counts: a selftest built the same way `reqidcheck selftest` already is, covering at least a done requirement with only production markers, a done requirement with a test marker, and an unrecognised file
- run once against the register as it stands today, and the result is reported rather than silently applied: any existing `done` requirement that would newly fail this rule is named in that report, not grandfathered in without anyone reading the list
