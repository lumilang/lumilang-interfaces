# CAP-11 — A 24-bit and a 32-bit frame is drawn and a 24-bit image linked in CI, so RGB888 support is not lost while no shipped image uses it

## need

24-bit colour stays a configurable depth, but since display-fleet#4378 no shipped image and no CI step draws RGB888:
LVGL's RGB888 blend code is linked only at 24 bits or more, and LumiLang's kernels write RGB565 rows. Code nothing exercises is
lost silently, and the flash ceiling counts 16-bit images only, so the cost of returning to 24 bits is seen by no gate. A
test draws documents at 24 and 32 bits on the host, and one chip image is linked at 24 bits.

## accepts

- `python3 lumilang/test_full_colour.py` draws the fixed band (lvbase's, EMPTY left out) and the probe set at 480x480 with `render_harness_24` and `render_harness_32` beside the 16-bit harness: every document the 16-bit harness draws draws, and its tree dump equals the 16-bit one
- each such frame, quantised to RGB565 (truncating), is within 5 RGB565 codes of the 16-bit frame (the 16-bit fill floors each translucent mix, up to a code a stacked layer), and its hash equals `lumilang/full_colour_golden.json`'s
- a set's frame has pixels off the RGB565 lattice at each depth; the 16-bit harness drawn as the 24-bit one, the RGB888 blend file removed, and the `LV_DRAW_SW_SUPPORT_RGB888` Kconfig guard flipped each turn the test or lvconf check red (`selftest`, and display-fleet#4388's control runs)
- `plugin/host/lvconf.py check SDKCONFIG` on a sdkconfig configured at 24 or 32 bits equals `harness.ref_lv_config` for that depth, and one at 16 bits the committed header
- the pull request step runs on a change to the colour, LVGL configuration, patches, blend or paint kernel paths it names, and on a change under a directory holding a document the golden names (`python3 lumilang/test_full_colour.py paths`), and the scheduled run draws every tracked document
- one esp32s3-4mb image linked at 24 bits (`PANEL_COLOR_DEPTH=24`) and one configured at 32 bits link or configure in the panel job on the scheduled run and a dispatch; the 24-bit image's flash is in the size report as a level, in no record a flash gate reads
- (not yet observed) the first pull request that changes the paint kernel runs the step green on CI

## note

2026-11-20: first runs. The host frame reader (`plugin/host/render/fb_format.h`) had no RGB888 case, so every 24-bit frame drawn before this was garbled and compared with itself only. All 554 tracked documents draw at 24 and 32 bits, their tree dumps equal the 16-bit ones and their 24-bit and 32-bit frames are equal; the quantised gap from the 16-bit frame is 0 to 4 codes (a 16-bit blend rounds at each layer).

2026-12-24: the limit is 5 codes. lumilang-engine#83's parking_tennis stacks five translucent shapes on its ball; the 16-bit fill floors each mix, so its 16-bit frame sits 5 codes below the 24-bit one on 4 pixels. The 24-bit and 32-bit mixes keep 8 bits a channel there.
