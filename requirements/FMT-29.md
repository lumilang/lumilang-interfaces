# FMT-29 — A document reads state only through values written in braces, and the panel reads them itself

## need

Models write `{key}` inside a string, and people find it easier than the object forms (17 to 19 of 47 replies in the
2026-10 trial). Two dialects double the reader, the checker and the guide, and a form only a checker understands fails
silently on a panel reached without it. So the panel reads the value language itself and nothing else: the object
forms are refused, except where a control writes a key back.

## accepts

- a value string is text outside braces and one expression inside each brace; a brace that is the whole string keeps its kind, a template is text (`panel/test/test_lumilang_value_v5.c`)
- the language is lumilang/SPEC.md §6's: numbers with `mm`, `%`, `px` or `deg`; state keys, `/key`, `.key`, parameters, binding names, `i`, `total` and `g.uptime`; quoted texts nested at most four deep; its operators and functions; `fixed()` rounds a half up and `pad()` never cuts a wider number
- `has(key)` takes a bare name only: `has('key')` and `has(key + 1)` are refused, by the panel as by the fleet API
- a key the state lacks reads as nothing: 0 in arithmetic and in a compare with a number, false in `has()`, nothing in a template; a text in arithmetic reads 0 and is counted (`kinds_refused`, UI-142)
- `lumilang/value_corpus.json` holds each case's result, the keys it reads and its refusal; the panel's host test checks each case's keys against the keys its program reads (`panel/test/test_lumilang_value_corpus.c`), and the fleet API's checker reads the same file
- only a document is read so, and only under `root`, `components`, `layers`, `classes` and `on`: state, a patch, a theme, a `globals` default and `meta` never are (`panel/test/test_luminode.c`)
- a value string is held as one node of its own kind, and a parsed document written back (`luminode_write()`: the dev restore, `lumilang.document()`) parses again as a document into the same tree, escapes and a text past 255 bytes included, over every corpus document (`panel/test/test_luminode.c`'s `round_trip()`)
- a value is at most 255 bytes, reads at most 8 names and writes at most 12 texts; a template writes at most 160 bytes, cut on a whole character and logged (F166); a value that does not compile shows as written and is logged (F190); none is silent
- a value is read again when a key it reads moves, in a narrow repaint and a server patch alike, and a class a value names repaints in place (`plugin/host/render/test_narrow_repaint.py`, `plugin/host/render/test_server_keys.py`)
- a label whose value picks between written texts fades between them on a patch (UI-66)
- an old read form, that is a `$` outside the reference table, an `expr` object, a compare (`eq` to `le`) or a pick (`then`/`else`), refuses the document with one message naming its line (`LUMINODE_E_OLD_FORM`, reported as `old_value_form`; `panel/test/test_luminode.c`)
- the reference table is one list in the parser (`VALUE_REFERENCES`, `lumilang/engine/luminode.c`): `value`, `checked`, `src`, `binding`, `each`, `emit` and a watched `change` keep a `$` reference, and a `$` or `expr` carrying `min`, `max` or `ease` keeps its range; the checker's table is the same list, and it only shrinks
- `python3 tools/valuemigrate.py check --repo` fails CI with file and line on an old read form left in a document, example, fixture, generator output, embedded C document, test, doc snippet or Python generator
- a panel announces `inline_values`, every manifest lists it, and a sender does not send a value string to a panel that does not announce it
- a `bar`'s, an `arc`'s, a `slider`'s and a `flow`'s `value`, a 3D polyline's flow too, may be an expression over state or a parameter, with its range in `{"expr", "min", "max"}`, and draws what its key draws, built and patched: `lumilang/test_shapes.py`
- the flash each chip pays is stated in the pull request (MEA-1)

## note

A panel without `inline_values` cannot tell the dialects apart, so the capability is the only discriminator a sender
has. The rewrite and prove modes of `tools/valuemigrate.py` are one-time tools; `check` stays.
