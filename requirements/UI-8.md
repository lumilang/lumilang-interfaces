# UI-8 — State shapes the tree — lists, conditional styles and layers, without coordinates

## need

A document could bind a value into a node and hide a node on a value, and that was all state could do to the tree. A list of rooms needed a node per room written out; a row that lights up needed two rows and two `hidden` bindings; a confirmation needed a second document. Each is the same: the shape of the screen depends on the state, and the format could not say so.

So a container may carry `each`, building one template child per item of a state array with `.field` bindings and a stated `max`; a style reference may be a condition on state; and a document may carry `layers`, overlays on the top layer over a scrim with a stated way to dismiss them. Rows past `max` are counted, a layer's targets are hit-tested by the checker, and an app target under a scrim is blocked.

## accepts

- `each` builds a template per item, `.field` reads the item, `max` caps it loudly, and the budget counts the template max times
- a style reference may be conditional on state, in the comparison form `hidden` already uses
- a class is found by name in the same time wherever the document's `classes` table states it: a class flipped after 200 unused ones compares no more names than one stated first, and turntable_house_v2 builds in 77.7 M host instructions with 200 unused classes before its own, where it took 116.4 M (`panel/test/test_lumilang_shapes.py`)
- a class named like a vocabulary word (`warn`, any colour token) applies as any other name does, in every form a `class` takes, its table indexed or walked (`panel/test/test_lumilang_shapes.py`)
- layers anchor and dismiss as declared, stack in document order, and the dump names holder, scrim and sheet so uicheck hit-tests them
- a modal never blocks the system's way out
- a layer goes from the top layer with its screen when anything but a render deletes that screen (`panel/test/test_lumilang_dev3.py`)
- a layer's sheet paints nothing: its root carries the fill, radius and edge, so a rounded root shows the scrim at its corners, not a square fill (`pages_sheet-open.png`)

## note

`build_children()` (the `each` template), `apply_style_ref()` and `build_layers()` in
`lumilang/engine/lumilang.c`; `checkLayers` in `lumilang-tools/packages/lumilangcheck/lumilangcheck.js`; the
holder/scrim/sheet naming in `lumilang/uicheck.py`. `SPEC.md` §5, §6 and
§11.
