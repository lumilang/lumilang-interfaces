# FMT-5 — A document uses a versioned component library by id, and resolves to the document written out

## need

On 2026-09-28 the owner asked to manage the many Home Assistant components centrally, so there is one copy of each to maintain. The 18 `ha_widgets*` gallery pages each carry their own copies: 71,820 of their 93,003 bytes are `components`. lumilang-ha's tiles.py builds a different set again, so the gallery and the product drift, and nothing refuses a copy that has fallen behind. A library is the missing unit: its components, classes and looks, a version, and a stable id that a document imports under an alias in `use`, each library a scope of its own. Resolving a document inlines exactly what it reaches, so the panel and the renderer see one self-contained document (DEV-6). Design: docs/architecture/component-library.md.

## accepts

- lumilangcheck resolves `use`, mapping an alias to `"ha@1"`, `"ha@1.2.0"`, `"ha@1.2.0#<sha256>"` or an object that adds `look`, `import` and `classes`, with names qualified by alias (`ha.tile`) unless imported, to a document with no `use`, inlining each component the document reaches (followed transitively) and each class those name, conditional `then`/`else` included; each `lib_*` fixture resolves to the `.resolved.json` beside it (`test_lumilangcheck.mjs`)
- lumilangcheck refuses a library it cannot load, a version or pinned hash that does not match, a library whose `lumilang` major differs from the document's, a cycle of libraries, a name imported twice or named like a local one, an alias not in `use`, and a name the library does not export
- lumilangcheck also refuses an `import`, `classes` or `look` naming what the library lacks or keeps internal, a library naming outside its own scope, and a colour key in a look or patch set to a hex literal; each has its own rule name (`test_lumilangcheck.mjs`)
- libdoc, which every Python reader of a document goes through, refuses a document that is no JSON object (`null`, an array, a number, a string) with a message naming the file, from `resolved_text`, `resolved_path` and `resolved_paths` alike (`test_lumilang.py`)
- `resolve()` and `lumilanglib resolve` hand back what a panel is sent: std scale instances written out with what a literal repeat makes constant folded, or kept shared with their literal params folded where lumilangcheck refuses that or an instance binds state; lumilangcheck reads the document before that step; each `specialise_*` fixture specialises to its `.sent.json` (`test_specialise.mjs`)
- a kept std definition that one instance alone uses is sent with that instance's literal params written into it and what they make constant folded; the instance keeps only what it binds to state or writes as an expression (`test_specialise.mjs`)
- libcheck refuses a minor or patch version that removes a component or param, or changes a default, a key read or a verb emitted, compared with the last published version
- two libraries exporting one name resolve without conflict, and a library's own `use` is invisible to its importer (`test_lumilangcheck.mjs`)
- lumilang-lsp completes `ha.`, hovers an instance's qualified name, and goes from it to its definition in the library's file (`test_lsp.mjs`)
- every `ha_widgets*` page imports `ha@4` qualified and carries no `components` of its own, and every example frame is byte-identical to main's at 0, 700 and 1500 ms, at 320x240 and 800x480
- on the docs site, an ha page's editor shows no library content, and go-to-definition from an instance opens its library component read-only (`docs/verify_edit.mjs`); `/lib/ha` shows every component with its params and a render.wasm preview
- lumilang-ha compiles its tiles from the `ha` library fetched at integration load or update from Pages' `lib/ha/index.json` (no account, the public surface WEB-18 serves `virtual-panel/index.json` from), verified against a pinned sha256 constant in its own source (frontend.py's `VIRTUAL_FW` pattern), not a copy vendored into its git tree
- a mismatch refuses to build tiles instead of rendering silently, and CI fails when that pinned constant is missing from the published `index.json` (mirroring display-fleet-ha#48's `VIRTUAL_FW` check), not when a vendored file's hash differs

## note

Delivery is inline on the server for now; a panel-side cache waits on the
screen-switch measurement the design names. Harder to undo: the `use`
syntax, the `name@major` id and qualified import.
