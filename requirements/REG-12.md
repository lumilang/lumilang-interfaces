# REG-12 — An entry whose truth is not yet observed carries an `experiment:` naming the measure that decides it and when it comes due, and reqtrace lists the unobserved ones

## need

The register can say an entry is built on an assumption that expires
(`provisional`) and that a hardware fault's mechanism is written before it
is observed (`hypothesis`). It cannot say that a design claim - a 150 ms
step reads as motion, a cookbook raises first-try validity, a staged flow
earns its calls - is stated before anyone has measured it, with the
measurement that will decide it and a date it comes due. DES-1, UI-86 are that kind of entry, and today each carries its hypothesis as
prose in its note, where nothing lists it and nothing notices when it is
overdue. The header's own rule is that a field earns its keep when it
generates a work list, and an entry that could never come due "reads as
handled and does nothing".

## accepts

- an entry may carry `experiment:` with four keys: `hypothesis` (what the element does for a viewer or a model), `measure` (the check or `benchmarks/` record that decides it), `until` (a phase or condition), `outcome` (`unobserved`, `held` or `refuted`); the entry's status stays `open` until the outcome lands
- `reqtrace experiments` lists every entry whose outcome is `unobserved`, with its measure and its due condition
- `reqtrace check` refuses an `experiment:` without `measure` or `until`, and flags a `done` entry whose outcome is still `unobserved`, the way it flags a `done` entry that still carries a `hypothesis`
- `reqtrace show <ID>` prints the experiment as it prints `hypothesis` and `provisional`
- reqtrace's own tests cover each refusal, and the header paragraph beside `provisional` says what the field is for and what it is not
- DES-1 and UI-86 move their hypothesis prose into the field once it exists

## note

Why a field and not an `EXP-*` prefix or `serves: [experiment]`: the
register's own history. `graph: parked` was retired because it "ended up
being a status wearing a grouping's clothes"; an EXP id would have to move
when the experiment resolves, and `serves` values are drivers - reasons the
product exists - which reqtrace fails on an unknown name. The shape is
`provisional`'s: a keyed map, refused when malformed, with a work-list
command (`revisit` there, `experiments` here). Outside the repo the same
three-state vocabulary recurs: IETF Experimental, PEP 1 Provisional, Rust
feature gates. Until this field exists no entry carries `experiment:`;
reqtrace does not refuse an unknown key today, which is exactly why an
unregistered one would rot silently. Evidence and prior art:
`research/scene-cookbooks/report.md`.
