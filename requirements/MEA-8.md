# MEA-8 — What one render of a document costs is counted deterministically on the host, and costs a release image nothing

## need

The engine counts layout passes, state reads and probes, but not what a render costs in pixels, pool bytes
or instructions, and a timed figure moves between runs. A slow or pool-hungry document has to reproduce
exactly, with the same number, on any host, or a fuzzer cannot rank it and a fix cannot show it helped.

The area a refresh flushes is screen coverage, not work: a backdrop whose layers overlap five times flushes one screenful and costs 54 M wasm instructions. Nothing counted the pixels rasterised, so overdraw and the dear kinds of pixel were invisible to every tool and to an author, human or model, optimising a document.

## accepts

- one render on the host reports, as numbers equal on every run of the same input in a fresh process (in one long fuzzing process within about 1 %), the area invalidated and the area drawn (total and the largest frame), the widgets built and the engine's existing counters
- it also reports the pool bytes the build holds and its peak while drawing beside the fixed pool figure a load is admitted with (`lumilang_pool_debug_load_bytes()`), and a work-unit count (code edges executed, engine and LVGL, in the fuzz build)
- a release image's engine gains no counter increment on any path; only an uncalled accessor, which the linker drops
- lumilang/fuzz/README.md names each counter, what it counts and where it is not comparable (a 64-bit host's pool bytes against a 32-bit target's, a gcc build's work units against clang's)
- a host render reports the pixels and calls of a draw in eight kinds (flat, blend, masked, kernel, poly, image, text, other), for its first draw, the latest and the total, beside the area flushed, as one versioned struct and the JSON of it, one add per blend call and never per pixel (`panel/test/test_lvgl_patches.py`)
- render_harness `--counters`, `host_render --phases`, `rendercost.py run --tiers pixels`, retromeasure's probe and render.wasm give that JSON unchanged (`plugin/host/render/test_pixel_meter.py`, `tools/test_rendercost.py`)
- on a 320x240 page one opaque 100x50 box adds exactly 5,000 flat pixels in one call, two stacked add 10,000, a translucent box over a ramp 5,000 blend and 5,000 kernel, a glowing box 5,000 kernel; a rounded box's masked pixels are an upper bound (`plugin/host/render/test_pixel_meter.py`)
- a render_harness built without the meter draws the same picture, reports the same counters but the raster ones (0) and prints no pixel-meter line; a board image built without it is byte-identical to one built before it (note)
- the meter costs under 1.1 % of a draw's instructions (note); its estimate of a draw's C3 instructions and frames is [I], never a gate, fitted on host callgrind by `tools/pixel_meter_fit.py` and held to its prices file (`tools/test_pixel_meter_fit.py`)
- lumilang/fuzz/README.md names each kind, which are upper bounds, what the estimate prices, its error on documents held out of the fit, and what the meter does not cover

## note

Checked 2026-10-13 against an esp32s3 with quad PSRAM in QEMU (`-icount`, 480x480, research/shapes3d-poc/bench):
a document's pool cost from the 32-bit fuzz build came within 1-3 % of the target's on four documents, the 64-bit
build's 27-38 % over; the host's dearest work units per byte (a 24 px icon in a 4096 px box) was also the target's
dearest static frame, 35.1 M instructions against 7.1 M at most for the others.
research/lumilang-perf-fuzz-2026-10/README.md has the tables.

The meter, checked 2026-11-05: esp32c3 and esp32s3 images built without it equal main's in text, data, bss, bin size and every section's bytes;
with it on in the engine and LVGL they would grow by 2.2 and 2.3 KB of flash and 0.6 and 0.7 KB of static RAM. Callgrind Ir over four documents:
0.2 to 1.1 % of a draw.
