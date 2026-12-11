# CAP-1 — The widget ceiling is the records' own, and the pool is charged the screen

## need

Widget allocation fails silently when LVGL's fixed pool is exhausted —
the screen comes back faster and emptier, with no error. The pool must
be sized for the busiest screen the product allows, and that ceiling
must be a stated number rather than a surprise.

## accepts

- the maximum widgets per screen is documented and enforced: on records `LUMILANG_RECORDS_MAX_NODES`, 32,767, whatever the pool holds (`the_widget_ceiling_is_the_records_not_the_pool`)
- exhausting the pool produces an error, not a quiet partial screen
- no document is costed before it is built: a load allocates in LumiLang's heap until an allocation would cut into the heap's headroom (`LUMINODE_HEAP_RESERVE`), and is then refused whole, everything it took freed and the screen before it kept (F110 names the bytes asked and the bytes free; DEV-24, `panel/test/test_lumilang_oom.py`)
- a document the pool refused, asked for again with any state, is refused before it is parsed into a build, said once, until the pool has a load's room
- a document counts the widgets of the pages it can show at once, not every page it holds: siblings each hidden by `"{KEY != N}"` on one KEY, with no `when` and a different N each, count their largest, and anything not provably exclusive keeps the sum (`lumilang/test_lumilangcheck.mjs`)
- a build that would show a second of those pages (KEY absent or not a number) is refused with F111 before anything is built, and the previous screen is put back; `pages_sonos` with no state is refused so on the device and lumilangcheck, and admitted with one page shown; `test_theme_live.py` draws each example at its own state
- a load starts only while the pool has free what any screen may come to hold, `LUMILANG_RECORDS_POOL_BYTES` (928 B on 32 bits, 1,504 B on 64) and `LUMILANG_EASE_SLOTS` 16 animations of `LUMILANG_EASE_POOL_BYTES` (108 B, 160 B), plus `LUMILANG_POOL_RESERVE` 2,048 B: 4,704 B on 32 bits, the same figure whatever the document (F241); the engine walks no document to charge it
- on every board in `boards/*.yml`, esp32-2424s012's 24,576 B pool the smallest, no `lumilang/examples` document that builds holds more pool after its load, its eases mid-sweep, than that fixed figure less the reserve (`lumilang/examples/check_boards.py`, its undercharged failure)
- a text node is LumiLang's own object drawn through `lv_draw_label`, not an `lv_label`
- no document is refused for its circle masks (F165 retired with the object walk); `lumilang/fuzz/regress/F3358-*` and `M-draw-masks-*` draw with no assert on any board in `boards/*.yml` (#3358)
- `lumilang/fuzz/regress/F3360-*` never asserts at 32 KB (#3360)
- a `%` size LVGL cannot hold, fractional or an expression's, is kept in its record in LumiLang's heap, refused there past the room (F110)
- a 64-bit host build has the board's free pool times the corpus ratio of its charge to a 32-bit build's, plus what its resident objects cost more (`plugin/host/lv_host_pool.h`, `benchmarks/host-pool-ratio.yml`); each `lumilang/examples` document on each board builds or is refused as on a 32-bit host build, or the difference is named there (#3360)
- every image class's LVGL pool is at least its boards' floor, the corpus's tightest draw plus the panel's layers plus the larger of 25 % and 4 KiB; a pool one granule under fails naming board, document and screen, and the tightest documents draw as at 96 KB (`tools/test_pool_floor.py`)
- no image links `lv_label`: the refusal screen and the panel's own overlays draw LumiLang's text object through `lumilang/include`, and `benchmarks/lvgl-usage.json` refuses `widget-label` (CAP-8)
- a document whose nested repeats and lists multiply past the record limit is refused by the build at the record past it, nothing of it kept: `lumilang/fuzz/regress/A-s_repeat_nested_wrap` is refused under ASan+UBSan

## note

Status `gap`: the ceiling is derived, not stated per board. An S3 with PSRAM
and a C3 with about 96 KB free should not share one constant; the `display:`
block that would carry it is display-fleet#36 (the unmet line is the first).
The pool also has claimants the arithmetic does not see: draw buffers and the
hand-built screen (UI-10).

Decisions: 2026-11-16 records keep no widget in the pool, so the per-kind table and its byte
charges are deleted; a document's memory is LumiLang's heap (CAP-2). 2026-09-04 96 KB, bisected against `pool-worst-case.yml`; 2026-11-18 40,960 B PSRAM (P4 65,536), 20,480 B internal (DEC-318); LV_USE_SPAN off. 2026-10-22 a 32-bit board is charged its
own column, measured on QEMU (`benchmarks/cap1-rv32-costs.yml`);
style properties past ten ride on its 1/8 margin.
Reopen when a board reports its own peak, a document
admitted on a board halts in LV_ASSERT_MALLOC, or the pool moves to PSRAM
(`~/research/ram-budget-remainder.md`).
