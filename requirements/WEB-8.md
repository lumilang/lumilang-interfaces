# WEB-8 — The LumiLang site is a manual - every example renders live and edits against the real schema

## need

The documentation site runs the format rather than narrating it: every worked
example is drawn live by the same `render.wasm` the panel uses (WEB-7), up to
30 times a second. Only screens on view are drawn, and one whose last thirty
frames were identical backs its rate off.

The editor reads the schema and nothing else, since a hand-written second
table would drift: the language server (WEB-12) asks it what belongs at the
cursor, and the panel and theme lists come from the files the simulator and
panel generate. The one thing it cannot do, and says so on the page, is
animate a `state` transition: every frame is rendered from a cold boot
(SPEC.md section 9), as a panel's first frame is, and a cold frame has no
value to leave, so a bound value changes on its frame instead of easing.

## accepts

- every example with a `.lumi.json`/`.state.json` pair on disk renders through the same `render.wasm` the panel simulator uses, with no second renderer or parser in the docs site
- a screen already drawn at least once costs no further render while scrolled out of view, and resumes without a jump in its own clock once scrolled back; a screen that has never been on screen still draws exactly one frame regardless, so it has a picture to hold rather than a placeholder that never resolves
- under a worked example's screen the renderer's own counts read LVGL's pool in use beside its high-water mark and the live heap beside its peak since the cold frame; `docs/verify_drag.mjs` in headless Chrome sees the live heap's current figure change during the slider's drag and LVGL's hold still and no "kept", "640-byte pieces" or "calibration scenarios" text
- a screen whose last thirty frames were byte-identical backs its render rate off rather than holding 30fps on a picture indistinguishable from the one before it, or stopping outright
- the editor's own hints - what a property means, what may be written at the cursor - are read from `lumilang-tools/packages/lumilangcheck/lumilang.schema.json` alone, and a property the schema gains needs no change here to be explained (the third hint, "what is wrong with the document", is WEB-12's)
- the panel sizes and themes offered on a screen come from the same generated files (`../sim/docs.json`, `lumilang/theme.json`) the panel and the simulator read, not a copy kept beside them
- an example on disk that the landing page places in no group, or a group naming an example that is not on disk, fails the docs build; the served page only logs a warning and still renders
- an example whose `renders.conf` first row is round draws round on its index card as well as its page, and both open at the dpi `render.sh` drew its committed PNG at, read out of `render.sh` at build (headless Chrome, `docs/verify_round.mjs`)
- every frame is drawn from a cold boot of the document, and a `lumilang-tools/packages/lumilangcheck/motion.json` `state` transition is documented as not firing on this page rather than left for a reader to discover as a bug
- the index's `sunburst` card draws `sunburst` by default, and a switch on the card draws `sunburst-tri` instead, both through render.wasm
- a polygons page (`?page=polygons`), linked from the navigation, says what a `polygon` is against a `line`, how its points are written and turned by `rotate`, that it fills in one pass with no seam, and what each costs animating, beside live renders of both sunburst variants; the docs build fails if an example it draws is missing
- `docs/verify_polygons.mjs`, against the built page served beside render.wasm in headless Chrome, sees no console error on `?page=polygons`, the index or `?ex=sunburst-tri`, both polygons-page renders drawn with more than two colours, and the sunburst card's switch changing its render
- each screen on a page draws through a render instance of its own (document, frame, clock, drag), so every overview card's pixels are nearest its own example's cold render after a fresh load, after opening three examples and going back, and after theme, mode and display switches; a drag on one coordinates canvas survives one on the other (`docs/verify_cards.mjs`)
- a drag on a card's screen (the Art page's turntable_house) stays on the page, where a click on the card opens its example (`docs/verify_cards.mjs`, CI)

## note

Residency (keeping the previous frame instead of a fresh boot) is a separate
open question: display-fleet#727 gives some documents a resident path and
found it helps patchable scalars (espresso's boiler and pressure) but not
structural class flips (window-blinds' slats, 23 of 26 bound properties, per
#715). Until it lands every example pays the cold-boot cost uniformly. "What
is wrong with the document" was suspended on 2026-09-19 (a whole-tree
`Draft07.validate()` froze the tab on five examples) and returned as WEB-12's
per-node walk in a web worker.
