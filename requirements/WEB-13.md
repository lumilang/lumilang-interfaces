# WEB-13 — A LumiLang document has an HTML-like XML form that converts to LumiLang JSON and back, with every JSON value mapped to its XML span

## need

LumiLang can be written in an XML mode of the editor: elements named
by node type, properties as attributes, closer to HTML than nested JSON
objects. lumilangcheck.js and the WEB-12 language server judge JSON, so the
XML form must convert to the same JSON and back without loss, and every
JSON value must lead back to the XML text it came from, so a diagnostic
computed on the JSON is shown at the right place in the XML, down to a
character inside an expression.

## accepts

- `lumilang-tools/packages/lumilang-xml/SPEC.md` defines the dialect: `<lumilang id>` holding `<classes>` and one root element, an element per node named by its `type`, scalar properties as attributes, a label's or button's text as element text, one attribute syntax for bindings and expressions, and a written form for points, `repeat.binding`, `ease` and `on.tap`, with one document shown as JSON and as XML
- a `line`'s or `polygon`'s points are child elements that mix in order: `<point x y/>` or `<point radius angle/>` (numbers, bindings or expressions), `<points>` holding literal-number `x,y` pairs (`kind="polar"`: `radius,angle`), and `<repeat count period><point .../></repeat>` for generated points
- JSON to XML writes each run of number pairs as `<points>`, a generated run as `<repeat>` and anything else as `<point>`; a `points` attribute on a shape is refused
- converting every document under `lumilang/examples/`, `lumilang/fixtures/` and `tools/lumilang-lsp/fixtures/` to XML and back yields a JSON value equal to the original (an `[x, y]` holding a binding or expression reads back as the same position `{x, y}`), and converting that XML to JSON and back to XML yields the same text
- XML to JSON returns a source map giving, for every JSON path, the XML span of its key and of its value; a string read from an attribute maps each of its characters to its offset in the XML text, entities included
- a malformed XML document is refused with the offset, line and column of the fault in the XML text
- a diagnostic carrying a range in the converted JSON text is moved to the XML range its path maps to; for the LSP fixtures' lumilangcheck diagnostics it lands on the element or attribute the message names, and an expression error at a character offset lands on that character inside the XML attribute
- `node tools/lumilang-xml/test_lumilangxml.mjs` checks all of the above and fails when a round trip or a mapped offset is wrong; `node tools/lumilang-lsp/test_lsp.mjs` checks the XML diagnostics, a quick fix, completion, hover, colours and symbols over stdio; CI runs both and `docs/verify_edit.mjs`
- `lumilang-lsp` serves a document whose languageId is `xml` or whose URI ends `.lumi.xml` as LumiLang XML: it converts it and publishes the diagnostics, related information and quick fixes the same document gets as JSON, at the XML ranges the source map gives; an XML error is one diagnostic at its XML offset, and lumilangcheck is not run
- in an XML document, completion after `<` offers the node elements (plus `classes` and `layer` inside `<lumilang>`, `class` inside `<classes>`), inside a `line` or `polygon` `point`, `points` and `repeat`, and in start tags the coordinates, `kind`, `count`/`period`, the attributes the schema allows for that element, dotted names inside an object, enum values and the document's style names in `class`
- hover on an element name gives that node kind's schema description and its attributes, and on an attribute or value the JSON server's own hover at the key or value it maps to; colours and symbols are mapped the same way
- an example page opens its document as LumiLang XML, or as JSON when JSON is the form last chosen in this browser (kept in localStorage; unreadable or unwritable storage means XML)
- a JSON/XML switch converts the document in place and keeps diagnostics, hovers and the render following the text in either form; switching a document that does not convert leaves the text and shows why
- in the docs editor an XML construct is coloured as its JSON spelling: `<lumilang>`, `<classes>`, `<class>`, `<layer>`, `<point>`, `<points>` and a shape's `<repeat>` as structure, a name as its key, an element as its node type, `{...}` and `{= ...}` as bindings, a label's text and `<points>` pairs as the string and numbers they read as
- in the docs editor's XML form, typing a start tag's `>` inserts its end tag after the cursor; `docs/verify_edit.mjs` types `<box>` and sees `</box>` follow it
- `docs/verify_edit.mjs` opens an example page in XML, makes an expression error and sees the underline on exactly its characters inside the XML attribute, switches to JSON and sees a reload open in JSON, and sees a page whose localStorage throws open in XML with no console error

## note

torture_home_full reads back its line and polygon points as [x, y] where the specification writes {x, y}; test_lumilangxml.mjs names it in READS_BACK_WRONG.
