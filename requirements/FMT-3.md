# FMT-3 — A lumilang change proven on one document is not yet a permanent one

## need

LumiLang's schema and spec are still in flux, and the owner expects that to
continue: changes made by proofs of concept must be identifiable, and changes
in lumilang should be generalised solutions that other use-cases can reuse.
Proving an idea on one document is legitimate, but a merged schema surface
reads as permanent.

`needle.nudge` and `scale.scale_needles` (UI-31, UI-32) are the incident: each
shipped to prove out one production document with no POC marker and no second
caller, and UI-31's "three real watchfaces" accepts line was never checked
before merge. Both were removed on 2026-09-20 (display-fleet#760;
`lumilang/CLAUDE.md`: a POC is marked as one).

So the two must be told apart where they enter the register: marking a POC
keeps proving cheap without letting it read as done, and an unmarked change
claims it generalises, checked against real callers, not the one case that
motivated it.

## accepts

- a schema or spec addition proven on a single document carries a visible POC marker (a `poc_`-prefixed property, or an equally clear marker on the entry that adds it, per `lumilang/CLAUDE.md`) until a second, independently motivated real caller shows it generalises; the marker comes off only when that caller is named in the requirement's accepts line
- a capability requirement's accepts line claiming a generalised, non-POC schema or spec surface names at least two real callers it is demonstrated against: documents doing independently motivated work, not two fixtures written to pass one test or one document counted twice (UI-31's "three real watchfaces" stated this bar and was never checked)

## note

No mechanical checker exists. A `poc_`-prefixed property is greppable in
`lumilang.schema.json`, but whether an accepts line's callers are real,
independent and non-fixture is a judgement, not a count a
baseline/check/record ratchet can make. display-fleet#761, filed off #760's
review, tracks the gap and sketches two shapes; until it lands this is
enforced by review, as `lumilang/CLAUDE.md`'s `poc_` convention is.
