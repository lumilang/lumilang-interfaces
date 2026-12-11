# UI-5 — A view may scroll, and a checker can tell that from clipped

## need

Two things arrived together. First, the size-class boundaries were compared in
pixels: a short axis under 360 px was `compact`, so 320x240 (49 mm) and
800x480 (92 mm) both came out compact, while the 1.43" round panel (26 mm, the
smallest in the fleet) graded `regular`. The boundaries are millimetres now
(42 and 100), since everything a finger deals with is a physical distance
(UI-1).

Second, nothing scrolled, on purpose: a layout that can slide has no
screenshot that is a fact. But a list longer than a 240 px panel loses its
last row, so scrolling is opt-in per node and fixed: a reserved scrollbar
lane, no momentum, no chaining, a 2 mm drag threshold. That collides with the
4 mm system gesture, so movement beginning in the bottom gesture strip never
scrolls, and a checker needs a third state: below the fold is not clipped.

## accepts

- scrolling is opt-in per node and off everywhere else
- a scrolling view shows a scrollbar or a partly visible next row, and a screen that shows neither fails
- an exit control is never below the fold
- a checker distinguishes clipped from below the fold, and the dump carries the fact that separates them
- the drag threshold is a physical distance, and it does not collide with the system edge gesture
- a drag that starts anywhere on a scrolling view, its plain content included, scrolls it, however often it is repeated: `panel/test/test_drag_gesture.mjs` (render.wasm, real LVGL) scrolls a column twice from a non-clickable card, then sees a tap straight after report once and a slider scrolled into view report once on release
- a node scrolls on each axis it is written to, as far as its children and their margins run past its view there, a drag moving the axis it leans along; a child placed by `at` stays put, adds no room and is no snap page: `panel/test/test_lumilang_scroll_room.py` (records build)
- a state patch that reads a two-way scroller again leaves it where it was on both axes: `panel/test/test_lumilang_scroll_room.py` (records build)
- a state patch that takes a record's scroll away ends its sweep and its scrollbar fade at once, so none runs on a record that does not scroll, whether a button's caption takes its slot back or its screen is dropped: `panel/test/test_lumilang_scroll_room.py` (records build) and the seq fixtures `lumilang/fuzz/regress/scroll_off_*.seq`
- a page that hides under a finger dragging a record in it leaves that drag with no scroller: the next moves read no record, the lift fires no tap or hold above the page (UI-57) and the next press starts clean: `panel/test/test_lumilang_scroll_room.py` (records build, under AddressSanitizer), `lumilang/fuzz/regress/scroll_cut_*.seq`
- a page hidden before a finger's first move leaves the press to an outer scroller that took it, which then scrolls; a page shown again under a finger that dragged its old record is not scrolled by it: `panel/test/test_lumilang_scroll_room.py` (records build)
- a fast swipe moves one page: `tools/websim/test_drag.js` (render.wasm, real LVGL) flicks a snapping carousel in 160 ms and it settles on the next card, not past it (and the same release judged on the faked tree, each axis, by `panel/test/test_lumilang_snap.py`)

## note

Decided: the strip rule lives in the gesture layer (`GEST_STRIP_MM`), over the
active screen and, after display-fleet#49 found the settings sheet unpinned,
the top layer. The precedence wake, system gesture, scroll, tap is TOUCH.md
rule 23, held by `plugin/host/scenarios/stroke-precedence.yml` and
mutation-checked both ways. The class boundaries and the 2 mm threshold were
read back against a fake LVGL until 2026-11-15 (records port: display-fleet#4178). Snapping moves one page per swipe
(display-fleet#1460). Knowingly unmet: the rule covers the bottom strip only,
so a horizontal scroll beginning at a side edge costs a back stroke that has a
fallback. Reopen if a document wants a horizontal list against the left edge.
