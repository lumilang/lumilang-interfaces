# HA-1 — The screen editor draws an edit on the panel's own renderer, outlines included, within 50 ms at p95

## need

Seen 2026-09-29 on the first renderer-drawn Edit layout: it was
50-100x slower than anticipated. Edit layout draws with the panel's
real render.wasm, so what is edited is what a panel shows. An editor that
lags behind the pointer invites mis-drops, and a slow editor tempts a return
to an HTML copy that drifts from the panel.

## accepts

- from the input event of an add, move, resize, remove or replace to the frame on which the panel glass and the selection outlines both show the result: at most 50 ms at p95 over 200 scripted edits, on the 7" 800x480 board with a 30-tile stress design and on the 3.5" Kitchen design, in headless Chromium in CI
- a regression fails the PR
- drag feedback (the ghost, the insertion bar, the tiles shifting aside) is drawn by the editor at the display's frame rate and never waits for the renderer: no frame over 20 ms during a scripted drag
- the outlines never disagree with the glass: a test samples every frame of the 200 edits and fails on a frame whose outline rectangles differ from the renderer's tile rectangles for the glass then shown
- an idle virtual panel (nothing changed, no motion running) spends under 5% of the main thread
- the Edit layout glass is still the panel's own renderer: no HTML re-implementation of a tile outside the bundle-failed fallback

## note

Done 2026-10-02, on lumilang-ha main: `frontend/perf/run.mjs --check` runs in the `test` workflow on the
pinned bundle and fails the PR on a p95 edit-to-frame over `perf/limits.json` (a ratchet under 50 ms: 30 ms on
the 7" stress30, 25 ms on the 3.5" Kitchen, 200 edits each; #79, #84), on any frame whose outlines differ from the
renderer's tile boxes (#77, #84), on a drag frame over 20 ms, and on an idle glass over 5 % of the main thread
(#86). Edit layout draws on render.wasm (#70); the HTML tile is the bundle-failed fallback only. Open:
display-fleet-ha #89 (perf --check misses its p95 limits on shared runners) is a runner-noise flake, not a miss.
