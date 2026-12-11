# LIC-1 — The wire format must not be the LVGL XML Specification

## need

LVGL's core is MIT, but the XML *Specification* carries a separate
licence (LVGL XML License v1.0, June 2025, LVGL LLC) that forbids
distributing any editor, layout designer, code generator or tool that
reads or writes XML in that Specification for use by customers or
partners, and forbids building public APIs or SDKs on it. Firmware that
loads XML is explicitly fine; a server product that composes screens for
customers is the restricted case, and that is the product. The loader is
MIT and may still be used — it is the format that is encumbered.

## accepts

- no customer-facing component authors or accepts LVGL XML Specification documents
- the wire format is defined by this project and versioned by this project
- removing LVGL leaves the wire format intact

## note

The format half is met in shipping code: `lumilang/include/lumilang.h` and `lumilang/engine/lumilang.c` build an LVGL widget tree through the MIT C API and read a LumiLang document, so no XML loader is compiled in. `lumilang/SPEC.md` and `lumilang-tools/packages/lumilangcheck/lumilang.schema.json` define that document (media type `application/vnd.LumiLang.lumilang+json`) and `lumilangcheck.js` refuses one that does not conform; all three accepts lines hold against those, as FMT-1 argues, and FMT-1 depends on this entry. The server half is not met, as there is no server (`projects.server` says `code: none yet`); the need names that as the restricted case, so the entry stays `open`, meaning undecided, not unbuilt. Until 2026-09-04 the only two `@req LIC-1` markers were in `lumilang/renderer/`, a deleted pre-merge renderer copy: a licence constraint whose only evidence is dead code is misfiled or unmet, and these were misfiled, left behind when the renderer moved into `panel/main/`. They are re-anchored to the code that satisfies it.

