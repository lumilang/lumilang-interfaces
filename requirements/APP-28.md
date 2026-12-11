# APP-28 — Every surface of the Android app draws in 32 bits a pixel, so gradients, shadows and glows do not band

## need

A phone draws a LumiLang document in 16 bits (RGB565), which has 32 steps of red and blue and 64 of green: a gradient
shows bands, a soft shadow or a glow shows rings, and a card at half opacity over a picture steps in tone. The engine
already draws in 32 bits where a build asks (CAP-11); the Android app asks, on every surface (the app's screen, the
widgets, the screen saver, the display window and the floating window), and no chip image changes.

## accepts

- both libraries are built with LVGL at LV_COLOR_DEPTH 32 (`harness.ANDROID_COLOUR`), and a widget's picture of a document equals the host renderer's picture at 32 bits, byte for byte (`android/test/test_widget_picture.py`)
- at 410x854 a gradient, a soft shadow and a glow document have at least 5, 3 and 2 times the distinct colours they have at 16 bits, and each 16-bit picture is 8 codes of 255 or more from the 32-bit one (`android/test/test_colour_32.py`)
- a plain two-stop `gradient-to` fill is drawn in 8 bits by LVGL's gradient, whose longest run of one colour in a row is a third of the 16-bit one (`paint_ramp_exact`, `test_colour_32.py`)
- a `bg` `"none"` half-opacity card keeps its alpha in the premultiplied bitmap (`test_widget_picture.py`)
- no firmware changes: every chip's linked totals equal main's (CI's size report), and the engine's additions stay behind LUMILANG_FULL_COLOUR and LUMILANG_TRANSPARENT_GROUND

## note

An 8-digit `#RRGGBBAA` is not a colour a LumiLang document may write (`lumilang/SPEC.md`): a document gets alpha from `opacity`,
`background-opacity` and the like, and a widget's empty ground from the theme (DEV-64). A colour with alpha is lumilang-tools'
syntax to decide. The decoded pictures of a document stay RGB565 (APP-25). The engine's fill kernel writes RGB565 rows: a three-stop, radial or conic ramp, a grain, a mark and `fill-glow` still step at 5-6-5 on a 32-bit layer; their rows on a 32-bit layer are mixed in 8 bits at each pixel's coverage (`rast_mix_word`), a flat fill-glow in its own colour, and cost what the 16-bit rows did (callgrind of one glow widget show, +1.3 %).
