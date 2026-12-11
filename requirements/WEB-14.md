# WEB-14 — A LumiLang document, XML or JSON, has one formatter that lays it out without changing what it means

## need

Hand-edited and generated documents drift into as many layouts as
authors, and a long expression written without spaces is hard to read.
One formatter serves both forms - the same code behind the
language server, the docs editor and a command line - so a layout is a
property of the document rather than of whoever last touched it, and CI
can hold the examples to it.

## accepts

- `@lumilang/format` formats LumiLang XML with two-space indentation, one attribute per line once the start tag passes 100 columns, a node's attributes in a stable order (`id`, `class`, the kind's own keys, the keys every widget takes, `style` and `at`, events last), `style` one declaration per line from three, one `<point>` per line and `<points>` wrapped at eight pairs
- it formats LumiLang JSON with two-space indentation and any array or object that fits on one line inline; in both forms one space either side of a binary operator and after a comma in every expression, and in XML a long expression broken before its outermost operators
- formatting is idempotent and never changes the parsed document: `node tools/lumilang-xml/test_format.mjs` formats every document under `lumilang/examples/`, `lumilang/fixtures/`, `tools/lumilang-lsp/fixtures/` and every plugin as JSON and as XML, and formats the result again to the same text
- the result parses to a document equal to the original but for key order and expression spacing; every expression it respaces has the same lumiexpr tokens, node count and verdict as before, and one that does not parse is left as written
- XML that does not convert, and any result that would convert to another document or drop a comment, is refused rather than formatted
- `lumilang-lsp` answers `textDocument/formatting` with one whole-document edit, none when the document is formatted already or does not parse; `test_lsp.mjs` checks both forms
- an example page's editor has a Format button and Shift-Alt-F, both through the language server; `docs/verify_edit.mjs` types an unformatted XML document and sees each lay it out
- `lumilang-format [--check | --write] FILE...` and `--stdin json|xml` format files; every `lumilang/examples/*/generate.py` writes its document through it, and CI runs `--check` over `lumilang/examples/*/*.lumi.json`

