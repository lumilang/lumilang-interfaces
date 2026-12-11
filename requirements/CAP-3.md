# CAP-3 — What a document costs against the same screen written by hand is bounded per dimension, and internal DRAM hardest

## need

LumiLang is worth having only if a screen that arrives as a document is not
significantly slower or larger than the same screen written by hand, and until
2026-09-05 the claim had no number and could not be false. Against a competent
hand-written arm drawing a byte-identical framebuffer, LumiLang is cheaper to
build a screen, level or cheaper on the LVGL pool, dearer on a state change
and a scroll, and dearer on the system heap, where the parsed document is
held.

So the bound is per dimension, and internal DRAM, the scarce resource, is
bounded hardest. LVGL's pool (CAP-1's account) and the system heap move in
opposite directions, and one bound over both would be wrong twice. A
state-change ratio is a cost accepted; a heap regression is not. Every figure
is host tier, an instruction or byte count, never cycles, milliseconds or
frames per second.

## accepts

- building a screen from a document costs no more instructions than the same screen written by hand: in every scenario with both a `lumilang` and a `raw` arm whose op is `build`, `swap` or `cycle`, the lumilang arm's `ir` is at most 1.00x the raw arm's
- the suite's tier is stated with its figures: x86-64, real LVGL at the target's own CONFIG_LV_* block, 96 KB pool, -Os, and instruction counts that are neither cycles nor frames per second
- an operation on a screen that is already up (op `update` or `scroll`) costs at most 3.00x the same operation written by hand, stated per scenario and never averaged across them
- the LVGL pool CAP-1 budgets is not paid for: in every scenario with both arms, the lumilang arm's `pool_used` and `pool_max` are at most 512 bytes above the raw arm's (raised from 128 with the LVGL 9.6.0 bump: an upstream style-cache default costs both arms 8 bytes per object)
- the renderer's own static internal DRAM stays under 6,144 bytes: `section/<arm>/bss` plus `section/<arm>/data` in the suite's output, `.data.rel.ro` excluded as an artefact of a position-independent host build
- the system heap is the account this abstraction is paid out of, and the peak during an operation, not the endpoint, is bounded: no scenario's `ram_peak` reaches 40,960 bytes on the host tier
- that bound stays loose on purpose: one that tracks the last measurement is a reading, not a bound
- the bounds above are held by a ratchet and not by a reading: `python3 panel/test/lvglcmp/suite.py check <bindir>` exits non-zero when any figure has got worse by more than its stated threshold (`ir` 2%, `ram_live` and `ram_peak` 2% or 64 bytes, `pool_used` and `pool_max` 2% or 128 bytes, `.bss` and `.data` 1% or 16 bytes)
- that check also fails when a figure that used to be measured is no longer measured, and when two arms that must draw one screen draw different pixels
- a state change inside an `each` is bounded by the same ratio as any other state change: `panel/test/lvglcmp/scenarios.json` carries a scenario with an `each` over N items, a hand-written recycler arm and an op of `update`, and that scenario passes
- the heap a document costs is asserted on the tier where a pointer is 32 bits rather than projected from a 64-bit host: a bytes-of-heap-per-byte-of-document figure taken on a board, with the board and the image version its boot banner printed, in a `glass:` line
- `baseline.json`'s `gaps` hold the scale's cost over lv_scale (UI-124); `suite.py check` fails when one widens; the lumilang arm draws a lowered scale and a layer sheet, as a panel is sent them
- `scenarios.json` carries `lumilang` and `stock` arms (the same screen in C with LVGL's `lv_arc`, `lv_bar`, `lv_slider`, `lv_button`) for arcs, bars, a slider, buttons, scroll and redraw, touch through each side's pointer path; `suite.py check` holds `diff_px`
- `panel/test/lvglcmp/rate.py` carries a `sunburst-tri` scenario beside `sunburst`, so a triangle ring's cost against a 4-point ring is re-measured by one command, not quoted
- the renderer's own cost for the example documents is a ratchet: LVGL pool high water, heap live and heap peak, at 480x320 and 320x240, are held to `benchmarks/memory-baseline.json` within max(16 B, 0.5%); a regression fails, and a saving only warns with the `record` line, which the scheduled run records through `tools/memhistory.py lower` (CI-40)
- `tools/memhistory.py record --baseline` rewrites the baseline and appends the PR's rows to `benchmarks/memory-history.csv`, which `verify` holds together and `check` measures on the wasm32 build, each tree document lowered as a panel is sent it (`tools/test_memhistory.py`)

## note

Measured position: `benchmarks/lvglcmp-suite.yml`, after FMT-2 replaced cJSON
in the renderer. Building is cheaper because widget creation is equal and the
difference is batched style writes; a state change costs about 2.3x to 2.6x.

Status `gap`, one line unmet: the heap a document costs is not yet measured on
a board (no `glass:` line). CAP-2 bounds how much there is to spend; depend on it once it lands.

