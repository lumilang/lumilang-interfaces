# FMT-6 — A `_` member in a lumilang document is a note, ignored by every reader and never reported

## need

The owner asked on 2026-09-30 whether a `_` note is supported in JSON, since a document benefits from one here and there. A document carries numbers that look arbitrary (a
16-point polygon, a 300 degree travel, a padding of half a cap) and JSON has no
comment. `"_doc": "why this is 62%"` is the usual answer, and it was not safe:
the renderer counted it in `ignored_props`, lumilangcheck rejected it in nearly
every object, and a bound value carrying one changed shape. A note must be
one rule, held at each place a document is first read, not a promise each
reader keeps for itself.

## accepts

- the parser drops every member whose key starts with `_`, at any depth and of any value, before a node or a count exists; it still reads the note for syntax, UTF-8 and numbers, so a broken note is refused as a broken document is (`panel/test/test_luminode.c`)
- a `_` member changes no node and adds nothing to `ignored_props` in a style, a class, a drag, an action or a state (`plugin/host/render/test_notes_ignored.py`: a `_` member in every object of every example)
- every shipped example and its state, rendered with `_doc` in every object, gives the same `@@LUMILANG` report and the same frame as written (`plugin/host/render/test_notes_ignored.py`)
- lumilangcheck, `resolve` and a library's sha see the document without its notes: no finding, no resolved text and no library hash changes (`lumilang/test_lumilangcheck.mjs`)
- lumilang-ha's `parse_document` drops notes before it checks and before it publishes, so a note costs no byte on the wire, and leaves the caller's own document as written (display-fleet-ha #98, not yet in this repo's pin)

## note

This is the one exception to FMT-2's promise that an unknown member is named:
`_` marks a member as the author's, not the format's, so a mistyped `_doc` is
not a typo to report. The word `_doc` is a convention, not a keyword; nothing
reads its value. A key of the format never starts with `_`, and a name a
document gives (id, class, component, `$` key) starts with a letter
(`lumilang.schema.json`'s `name`); only an `expr` could read a state key written
`_x`, and no shipped document does. Notes inside a
`points` object have no XML form and lumilang-xml refuses them; everywhere else
the XML twin carries them as `_doc` attributes. lumilang-mcp vendors its own copy
of lumilangcheck and takes the change when it is next synced.
