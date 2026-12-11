# REG-13 — A register entry stays within a word budget, and the count of entries over it only goes down

## need

The register is what every agent reads before it works, and an entry that
runs to thousands of words is read in full by every one of them. On
2026-10-15, 413 of 758 live entries were over a budget of 150 words for
`need`, 60 per `accepts` line and 150 for `note`: one `note` held 5,540
words and one `need` 2,593. The excess was investigation logs, dated
before/after measurements and PR-by-PR history, which belong in the PR, the
benchmark or the test. Nothing refused it, so each entry grew by the one
more paragraph that explained its own change.

## accepts

- `python3 tools/registersize.py check` fails when a live entry not in `tools/registersize-baseline.json` has a `need` over 150 words, an `accepts` line over 60 or a `note` over 150
- an entry in the baseline whose prose is edited fails until it is within budget, and an entry that falls within budget, goes obsolete or is deleted fails until `record` lowers the baseline
- `record` never adds or raises an entry; the one way a baseline grows is `record --approve ID --why` with a date and an issue or PR link, a diff the owner reviews
- an `accepts` line that reads as a measured before/after figure is printed as a warning and never fails
- `registersize.py selftest` shows each rule firing, and the check runs in the pre-push declared set and CI's validate job in about 2 s

## note

Decided 2026-10-15, with the register-trim batches that bring the baseline
down. Budget measured on main
that day: 334 of 777 within at 150/60/150; 40 per line was too tight, since
lines of 41 to 60 words are mostly genuine compound checks (SRV-20, HA-19,
HW-83). Reopen if the baseline stops falling for a month, or if a budget
word count proves to push real specification out of the register.
