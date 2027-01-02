# FMT-16 — A LumiLang document never computes on its own; only an input runs an action, and an action reads the state from before it

## need

LumiLang must never become Turing complete: of loops, state and mutation, at most two may combine in one
reaction, never all three (owner decision, 2026-10-21; DEC-189). A reaction is what one input (a finger,
a server message), one clock frame or one watcher starts, together with any reaction its writes start.
General logic is a Python app's (PLG-103), whose script runs beside the document (PLG-102). Three properties hold it:
only an input runs an action; an action is one assignment from the state before it; every iteration is
capped by a literal or by the device. A checker can then decide a document without evaluating it.

## accepts

- lumilangcheck refuses an action (`set`, `emit` or `nav`) on a watched `on.change` (`$` or `expr`) with rule `reaction`, ref FMT-16, and leaves a control's own `on.change` `set` alone; lumilang-tools `test_reaction.mjs` shows both, and the refusal's exact words
- lumilang.schema.json's change action refuses `set`, `emit` and `nav` beside `$` or `expr` for a standard 2020-12 validator
- lumilangcheck holds a table that classes every `on` trigger key in lumilang.schema.json as input or watcher; a test fails when the schema names a trigger the table lacks, and an action on a watcher trigger is refused
- a `set` value reads no clock or per-frame name (`g.uptime`, `tick`, `progress`), and a `shapes` child carries no `on` or `drag`; a test holds lumiexpr.js's `set` context and the schema to it
- all writes of one action read the state from before the action, so a host test's `{"a": "{b}", "b": "{a}"}` swaps `a` and `b`, in the panel engine and in the browser renderer alike
- an `emit` beside a `set` reports, once every key is written, each number the set wrote, `from` its key: a PIN key setting `n` and `pin` reports 1907, whichever key it lists first (`lumilang/test_set_snapshot.py`)
- one action writes at most 16 keys (LUMILANG_SET_KEYS); a key past them is dropped and logged, never written after the others
- every iteration count is a literal or a literal cap: `repeat.count` is a literal integer 0-16, an `each` the items of its state array (bounded by the state's 32 KiB), capped further by `each.limit` or `each_max` where stated, components non-recursive and at most 8 deep, a held `repeat` at most 50 steps at the device's rate; a schema test fails if any of them accepts a binding
- the panel engine, fed a document whose watched `on.change` carries `set`, `emit` and `nav` (bypassing lumilangcheck), with state pushed and time let pass, writes no key and sends no event (`lumilang/fuzz/regress/FMT16-watched-change-writes-nothing.seq`, the seq target's no-gesture rule)
- an app's script is no part of the document and is bounded by PLG-102

## note

The engine wires `set` for tap, hold and repeat only, so a watched change cannot write today; a guard in
`set_write()` lands with the first trigger that could reach it outside an input.
