# requirements/ — writing an entry that ages well

Root `CLAUDE.md` has REG-1's mechanics. This file is what makes an entry
worth reading months later.

## `need`: the gap, not the fix

A durable problem someone outside the codebase could follow — a symptom, a
measured cost, a user-visible gap — not what got changed to close it.
Good: `HW-1`. Mechanism prose belongs only where the requirement is
a mechanism, as in `HW-13`'s hardware timing contract.

## `accepts`: checkable, durable, never a function name as the subject

`REG-10` states the rule. Real numbers, a test that proves it, a scope
boundary. Naming a test file is fine; naming the internal function or flag
that implements it is not. Good: `SEC-1`, `FMT-1`. Bad: `UI-48`.

## Size: `REG-13` holds it, `python3 tools/registersize.py check`

Budget in words: `need` ≤150, each `accepts` line ≤60, `note` ≤150. The baseline
(`tools/registersize-baseline.json`) only lowers: a new breach fails, and an
over-budget entry you edit must come within budget. A genuine compound check
may stay: `record --approve ID --why "<date, issue link>"`, a diff the owner
reviews. Figures in an `accepts` line only warn.

- `need`: the durable gap, as a short paragraph someone outside the code can
  follow (symptom, cost, user-visible gap) and why it matters. Out: mechanism
  walk-throughs, how it got here, PR-by-PR narrative, dated measurements.
  Good: `WEB-40`. Trim: `CI-24`, `DOC-1`.
- `accepts`: one checkable statement per line, naming the check that proves it
  and the limit it holds ("a press costs at most 1.2× LVGL's own search
  (`benchmarks/touch-arbitration.yml`)"). Out: before/after figures,
  instruction counts, step lists, function or flag names as the subject
  (`REG-10`). Evidence goes to the benchmark, the test or the PR (`UI-57`,
  `UI-64`). Long but genuine: `SRV-20`, `HA-19`, `HW-83`; keep, or split in two.
- `note`: only a decision with its date, a link (issue or PR) and what would
  reopen it. Out: investigation logs, tier-by-tier proof, what was tried.
  That history stays in git and PRs; do not paste it anywhere new.
- Shortening never changes what is required: keep every requirement an
  `accepts` line states, and every decision's date and link.

## Where the rest goes

Code comments: root `CLAUDE.md`. Bug-fix narrative: nowhere committed.

## A second instance of the same claim is a signal

`REG-9`: before an entry restates a claim another already makes, ask
whether it is one shape appearing twice. It is a bias to weigh, not a rule.
