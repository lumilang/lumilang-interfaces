# WEB-12 — One LumiLang language server gives diagnostics, completion and hover in the docs editor and in desktop editors

## need

A LumiLang author sees lumilangcheck.js's verdict only by running it, and
the docs editor answered from its own copy of the schema lookups.
One language server built on lumilangcheck.js and lumilang.schema.json
should answer every editor: the docs site's example pages through a
web worker, VS Code and Neovim over stdio, so a check or a schema
description added once reaches all of them.

## accepts

- `lumilang-lsp --stdio` (@lumilang/lsp) speaks LSP and publishes every non-`info` finding of lumilangcheck.js's `check()` on the node, key, value or style it concerns; a finding that names no place goes out as a `lumilang/unlocated` notification, listed below the docs editor; a JSON syntax error is published at its offset and lumilangcheck is not run
- `check()` returns structured findings (severity, rule id, node path, property, token offset, or style or state key); `test_lumilangcheck.mjs` holds every checked document to that, and the server places a finding from those fields, never from message text; no message carries a JSON path
- an expression problem is ranged on its characters inside its `expr`; which names an expression may read where is one table in `lumilang-tools/packages/lumilangcheck/lumiexpr.js`, shared by checker and server through one document walk; an unbound rule name is an error and an unknown state name a warning, at its token
- an unused style, a `class` naming no style and a `$` naming no state key or binding are warnings; code actions offer did-you-mean, create a missing style and remove an unused one, in desktop editors and the docs editor alike
- completion offers the schema's properties for the node's `type`, a property's enum values, style names in `class`, state keys and bindings in `$`, ids in a route end, and inside an expression (JSON `expr` or XML `{= ...}`) the names its context binds and the functions; signature help marks the active parameter
- hover shows a property's schema description, a state value, an ease curve's plot, a colour token in dark, light and night, a style's properties with swatches, and a millimetre length in pixels; document symbols list the node tree by `id`, else `type`
- `documentColor` answers every colour token and hex literal with a swatch in the docs editor; a text colour below the theme model's APCA floor over its background is a warning; token values equal `lumilang/theme.py json`'s, held by test_lsp.mjs
- `semanticTokens/full` classes every word of JSON and LumiLang XML; the docs editor draws the last answer over lang-json/lang-xml highlighting, maps it through edits and drops stale answers; one `--hl-*` palette in `docs/src/style.css`, each colour at least 7:1 on the background, colours both forms alike
- `docs/verify_highlight.mjs` (headless Chrome, five examples, both forms) sees every word decorated, at least 7:1, coloured alike in both forms and re-coloured after a state name is retyped; a failure prints the editor text, LSP messages and runner load (`docs/evidence.mjs`); CI runs it
- the same server module runs in a browser web worker through `vscode-languageserver/browser`, importing lumilangcheck.js; `lumilang-tools/packages/lumilang-lsp/README.md` says how to attach it to VS Code and Neovim for `.lumi.json` and `.lumi.xml`
- an example page opens its document in a CodeMirror 6 editor connected to that worker, with diagnostics inline, brackets closed and matched, no own vertical scroll and no `touch-action`; the render follows the text through render.wasm while no error is reported, else keeps the last good render and shows the first error; the index page fetches no editor code
- `node tools/lumilang-lsp/test_lsp.mjs` checks over stdio one fixture per diagnostic and fix with its exact range, completion, hovers, colours and symbols, and that no example's diagnostic spans the whole document; CI runs it
- `docs/verify_edit.mjs` (built site, headless Chrome, phone and desktop) sees no editor code on the index page, an unknown property diagnosed and the canvas redrawn only once fixed, an expression error underlined on its token, a curve hover and a swatch, an unlocated finding listed below the editor, and a swipe on the editor scroll the page; CI runs it
