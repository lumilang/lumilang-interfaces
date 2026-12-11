# MEA-3 — A browser render counts its own instructions, per frame and per widget, identically on every run

## need

A frame's cost in the browser was a timer: `ms` under the docs screen, which moves with the machine, the tab and whatever else the page is doing, so two readings of the same document disagree and neither says what a panel would spend. CAP-3's figures are host callgrind instruction counts and UI-49 asks for the per-frame cost of a sweep; the browser had nothing comparable. The renderer module is the panel's own code, so it can count itself: a counter at the head of every straight-line run of wasm instructions makes a frame's cost the same on every run and machine, and a counter around each widget's draw says which widget spent it. Turning that into a share of the panel's 160 MHz CPU needs one calibration against a count taken where the instructions are real, and the estimate carries that calibration's spread.

## accepts

- `python3 tools/wasmsim/wasmmeter.py` writes a metered twin of the renderer module, and `tools/websim/mkwebsim.py` publishes it as `render.meter.wasm` beside `render.wasm`; the rewriter refuses an opcode it cannot decode rather than passing it through
- `node tools/websim/test_meter.js`: over 20 resumed espresso frames the metered and plain modules draw byte-identical frames, and two instances report identical per-frame, per-scope and per-widget counts; two cold runs of every calibration scenario report identical counts
- the same test: a widget's draw is its `lv_obj_redraw` span less its children's, the widgets' draws sum exactly to the `lv_obj_redraw` scope, and every drawn widget maps to its `@@W` line in the tree dump except LVGL's own undumped layers (at most two)
- `python3 tools/wasmsim/metercal.py --write` holds the `tick_bracket` count of a baseline and four scenarios (sunburst, clock-face, espresso, heatpump) against host callgrind Ir on the same sources and flags, and records the per-scenario ratio, the midpoint and the spread in `tools/wasmsim/meter-calibration.json`. Measured 0.516 to 0.610 Ir per wasm instruction, 0.563 +/- 8.3%
- a worked example's page shows, under its screen, `~X% of a 160 MHz CPU` animating and idle, computed from the metered counts and that ratio and labelled as an estimate, the calibration spread in its tooltip rather than its text; the page loads in headless Chrome with no console error
- the page's renderer draws in the board's partial bands at its 33 ms cadence (`--partial --board-loop`), a resumed frame's picture being the last refresh, and the estimate leaves the flush out as `panel/test/lvglcmp/rate.py` does
- `node tools/websim/test_meter.js` holds sunburst's count per second over resumed frames 16, 48 and 120 ms apart, each dividing its 240 ms feed, within 10% of each other
- `python3 tools/rendercost.py run DOC` reports, per document, parse, build, first draw, one state patch with its frames and 60 steady 33 ms frames from `host_render.c --phases`: callgrind Ir, metered wasm instructions, wasm32 heap and pool, and wall time native, in Node and in headless Chrome; two runs give identical Ir and wasm counts
- `python3 tools/rendercost.py run DOC --tiers pixels` reports the pixels the first draw and a patch's redraw rasterised, by kind and in calls, against the screen and the area flushed (MEA-8's meter), the same on every run and machine (`tools/test_rendercost.py`)
- `python3 tools/rendercost.py record` appends each tracked document's open, patch and mean steady frame at 480x320 and 800x480, as callgrind Ir and metered wasm instructions, to `benchmarks/render-cost-history.csv`, which is appended and never re-sorted; the three instruments (radar, AIS, attitude) are tracked
- the ratio is taken once against an esp32s3 build's own instruction count (QEMU `-icount`) on the same scenarios, and the page's estimate uses that ratio
- `python3 tools/lumilangcompare.py run A B --state S --event E --tiers host,c3` prints one tier-labelled table of variants with ratios to the first, a 2 % box pixel diff, and QEMU c3 `-icount` instructions, pool and heap; its bench is a debug module no release `panel.map` links (`tools/test_lumilangcompare.py`)
- the c3 bench image builds and links in CI on every pull request that changes it, `tools/bench_support.h`, LumiLang's headers or the panel's build of LVGL [chip build]
- on esp32s3 the QEMU benches count ICOUNT only inside a measured region, from zero, so warm-ups never reach its debug exception at 2^32 - 1; a lumilangcompare or parsebench region past it prints a FATAL line naming the region; three voxel_house variants with a patch event finish [QEMU]

## note

Related: CAP-3 (the host instruction counts this calibrates against)
and UI-49 (a sweep's per-frame cost). The counts are wasm instructions
executed, structure (`block`, `loop`, `end`, `else`) excluded; the
charges and the scope wrappers are not counted. The estimate counts
LVGL's timer handler and refresh every frame, less the host's flush (a
board's is DMA), and `lumilang_patch_state` only on a frame whose state changed,
because a panel re-renders only when the server sends a state; a frame
counts as idle once its picture has held for longer than one board frame. Binaryen 123 has no per-block counter pass,
hence a rewriter in `tools/wasmsim/`.
