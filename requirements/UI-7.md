# UI-7 — Lengths are millimetres, and a document says what happens when it does not fit

## need

`SPEC.md` accepted `"7mm"` for a width or height and pixels for everything
else, so a 2 mm gap written as 13 was right on one panel. Every rule in
`TOUCH.md` is physical, so the format must say physical things wherever a
length is taken (`min-*`, `max-*`, `padding`, `gap`, `radius`,
`border-width`), with one rounding rule, upward, shared by the renderer and
the checker so a 7 mm floor does not become 6.9 mm.

The same pass closes the ways a document silently failed to fit: a row that
does not wrap cuts children off, two `50%` siblings with a gap exceed their
box, a bound label that grows pushes siblings off the panel, and a scrolling
page of keys rests half-shown. Each gets a declared behaviour (`wrap`, a
percent-plus-gap warning, label `overflow`, `max-lines`, `text-align`,
`scroll-snap`), not a one-document fix. Larger text steps font roles, never
millimetres.

## accepts

- every property that takes a length takes `Nmm`, and renderer and checker round it the same way, exactly: thousandths of a millimetre times the dpi over 25,400, up past 1/20 px, in integers on the panel and fractions in uicheck, so a length landing on the slack itself stays down on every board (`panel/test/test_lumilang_drag.c`, every dpi from 60 to 700)
- the shipped documents state touch and spacing sizes in millimetres, and their pixels are unchanged on the bench where no change was intended
- a row or col may wrap; a label says clip, ellipsis or wrap and how many lines; a scrolling container may snap to children
- percent shares that exceed their box once the gap is added are a warning from lumilangcheck and uicheck
- a row or col whose own child states `grow`, while it itself states no definite size on its own axis and nothing stretches it from its own parent, is a warning from lumilangcheck — `grow` divides a container's own size and never gives it one
- a row or col stretched across a parent that hugs is never 0 wide or high and takes its siblings' size, whether it carries a `max-width`, a scroll or a bound `%` (built or patched); a parent with a stated length, `grow` or not, cuts its stretched children to it and never lets them spill (`lumilang/test_stretch_hug.py`)
- a `min-width`, `min-height`, `max-width` or `max-height` given as a whole percent bounds the node at that share of its parent's content box (`lumilang/test_specification_layout.py`)
- a text-scale setting changes role sizes and nothing else
- a bound number shows the decimals of its binding's `step` whatever its value: with `step` 0.5, 20 reads "20.0" and 20.5 "20.5"
- a text cut with an ellipsis ends where LVGL 9.6's `lv_label` put its "...", and wraps, clips and sizes as it did: tree dumps, "..." included, match `lv_label`'s on every example and 48 synthetic documents; the pixels that differ are glyph ink outside the text's box, which `lv_label` drew into an extra area (`benchmarks/own-text-object.yml`)
- a label may reserve width, as a `reserve` text or, for a number bound with `min` and `max`, the wider of the two at its `step`; its box is at least that wide at every value, so its own alignment and every sibling keep their place, and a wider value widens the box rather than losing digits
- a sweep of one bound number through 19.5, 20, 20.5, −5 and 100 leaves every other node's box, and the reserved label's own box, where it was (`lumilang/test_layout.py`)
- a bound number in a row or col with no `reserve`, no `min`/`max` on its binding and no definite width is a warning from lumilangcheck, as is one whose key a drag part writes and whose binding states no `step`
- the schema, the renderer's reads and the manifest agree on the property set, and a test says so
- a number in a template (UI-132) shows the decimals `fixed()` gives it and, with `pad()`, a zero-filled whole part: `"{pad(fixed(n, 1), 2)}"` reads 7 as "07.0" (`lumilang/test_text_list.py`)

## note

`mm_to_px()` and `size_of()` in `lumilang/engine/lumilang.c` are mirrored by
`Panel.mm` in `lumilang/uicheck.py`; `lumilang/test_lumilang.py` compares the schema's
properties against the renderer's reads. `lumilang_set_scale()` steps roles. The
calculator, clock, DLNA, Sonos and TV remote documents were converted; the
calculator and clock are pixel-identical, the others changed where a 7 mm
floor or a true 2 mm gap was the point. 2026-09-27: a label whose number
changed length ("20" to "20.5") re-centred its row and moved the unit beside
it; `label_text()` in `lumilang/engine/lumilang_text_value.inc` now takes decimals from
the binding's `step` and `label_reserve()` holds the box. 2026-09-17:
`check_grow_axis()` closes the sibling case to the percent one: a row nested
with no `width` inside another row hugs its content, so a child stating `grow`
resolves to about 0, which silently collapsed a nested `col` in a POC;
`SPEC.md`'s fill/hug rule states it (`grow` divides a container's known size
and never gives the container one).
