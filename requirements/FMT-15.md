# FMT-15 — A document with a screen set is packed as a head and a piece per screen, and a panel reads and builds only the screens shown

## need

On 2026-10-13 the owner observed that random access into the deflated archive could give lazy loading of the LumiLang document. A panel parses every page of a multi-page document to show one: torture_home's first screen waits for 258 KB of text and a 110 KB tree on an esp32s3, and an esp32c3 refuses it outright. Design and measurements: research/lumilang-bundles-2026-10/DESIGN.md §E.

## accepts

- `lumilangpack pack --screens` splits a resolved document whose root holds a screen set (children each shown by one key, `"hidden": "{KEY != V}"`) into `doc/head`, `doc/index` and a piece per screen and per shared component (§E.1); a document without a screen set is packed whole
- all pieces joined give the document back byte for byte, and each screen alone gives the head with that screen
- `lumilang/engine/lumilazy.c` loads such a bundle: with `lazy` off every screen at once, with it on only the screens a build reaches, joined when a build reaches them and adopted keeping the panel's local state, the least recently reached dropped past a byte budget
- a piece that cannot be read, decoded or parsed is counted, logged once and left out; its screen shows the screen node with no children and the rest is unchanged
- `lumilang/test_lazy.py` draws every screen of three multi-page examples, reached by taps, identically from the document, the bundle joined whole, a screen at a time and a screen at a time with a 1-byte budget; and a broken piece as above
- an esp-idf image builds with `LUMILANG_LAZY=0`: the reach hook, its two helpers and their state are not linked, `lumilang_reach_hook()` is empty, and a host render harness built with it draws every tracked document as the default build does (`tools/corpus_parity.py`); the host, `lumilazy.c` and `lumilang/test_lazy.py` keep `LUMILANG_LAZY=1`
- `research/lumilang-bundles-2026-10/lazy` measures load, navigation and memory on QEMU esp32s3 with PSRAM and esp32c3 without (MEA-1)

## note

The flag is off on every board until a panel loads bundles at all (DEV-36). Next: idle prefetch of the
neighbouring screens, and on the `internal` class documents deflated with a 4 KB window streamed into the parser
(§E.7).
