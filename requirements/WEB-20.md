# WEB-20 — The docs site draws every screen at 2x pixels behind a switch that is off unless a reader turns it on

## need

A reader on a dense display sees the renderer's 1x pixels enlarged and
soft. A second build of the same renderer (`LUMILANG_DENSITY`, render-2x.wasm)
draws the same layout with twice the pixels, but is a second module to
fetch and a frame four times the work, and a panel's heap, pool, cost and
timing figures stand for a panel only at 1x. So the docs offer it as a
reader's choice and leave everything else as it was: what a panel runs,
what the virtual panel bundles, and what the page shows by default.

## accepts

- with nothing stored, on any display (devicePixelRatio 2 included), every docs screen draws at 1x through render.wasm and render-2x.wasm is not fetched
- the `2x pixels` switch in the navigation (the checkbox named `density`) gives every screen a canvas whose backing store is twice its 1x size and whose CSS box is unchanged, under the same max-width and max-height caps (an index card clamped to 170 px included); a tap on a named control still lands, and switching it off restores 1x
- the choice is kept per viewer in localStorage and never derived from the display; when render-2x.wasm cannot be loaded the switch stays off, states why in its status line and stores nothing
- render.wasm, render.meter.wasm and the firmware are built from the same sources with `LUMILANG_DENSITY` unset: their bytes and the d=1 output equal main's, `--density` is refused by them, and render-2x.wasm prints none of the heap, pool, cost or timing figures (they are read from a metered 1x frame beside it)
- at d=2 every widget box is twice its d=1 box to within 3 px plus 1% of its coordinate, on the five shipped panels
- at d=2 a document of fixed lengths whose containers state no gap lays out exactly twice its d=1 boxes on the five shipped panels: the card's gap, radius and padding follow the document's size in px, never the glass's (the exact fixtures of test_density.py)
- render-2x.wasm is rebuilt from the current sources on every publish, `--no-build` included, so it is never older than render.wasm: a g.uptime-driven example (instrument_radar) turns between two ticks at d=2 and the module ignores no property render.wasm reads
- mkwebsim.py builds render-2x.wasm into the docs sim directory, not into the virtual-panel bundle, and refuses to publish when it cannot

## note

docs/verify_density.mjs, plugin/host/render/test_density.py and
tools/websim/test_density.js. The extra download is render-2x.wasm,
fetched only when the switch is turned on; sizes are in the pull request
that added it. Not built for the HA virtual panel (display-fleet-ha#73).
