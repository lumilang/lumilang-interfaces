# FMT-2 — A lumilang document stays something a person can read and write by hand

## need

LumiLang exists so a screen can be written: a server composes one, a plugin ships
one, and a person edits a `.lumi.json` by hand. That is why it is JSON with
named members, not a binary. An unstated preference loses to a measurement;
this nearly has twice. Every costed parser replacement is cheaper if documents
are written for the parser: `~/research/reports/lumilang-fbs.md` measured
FlatBuffers at 1.49x less and 11.87 Ir per member against cJSON's 157.89, by
writing `{"pct": 50}` for `"50%"`.

So the constraint has a byte budget's standing: cheaper-but-unwritable is
refused; cheaper-and-writable is not. It is no freeze (renaming or adding
members is legal). Forbidden is what a person cannot produce without a tool: a
positional tuple, a packed string, a member whose meaning a sibling tag
decides, a map turned into pairs. An unrecognised property stays named in
`ignored_props` (`SPEC.md` section 10); silent typos cannot be written by
hand.

## accepts

- every member a document carries is named where it is written: no positional tuple, no value packed into a string that has to be split on a separator, and no member whose meaning is decided by a sibling type tag
- a map written by the document's author - `classes`, `set` - stays a JSON object keyed by that author's name, and is not re-expressed as an array of key/value pairs
- a screen can be written from SPEC.md alone with no generator and no schema-aware editor, and lumilang/fixtures holds documents written that way
- an unrecognised member is ignored and NAMED, per SPEC.md section 10, so a typo is reported rather than silent - a representation that cannot carry a name it does not recognise cannot be the transport
- lumilangcheck names the document member it refuses, and its message quotes that member's own spelling
- a change to the format is judged against this requirement in the change that makes it, and a change a person could not have written by hand is refused however well it measures - quoting a scalar is allowed, replacing it with an object is not
