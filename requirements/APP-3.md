# APP-3 — The optional Android display app can be a display that enrols like a panel, announces its logical size and scale, and reports no figure at 2x

## need

The Android display app is optional and aimed at low-end devices (the management app is APP-1's Capacitor app). A phone or tablet left on a wall should show a LumiLang document as a panel does, with no second protocol. It is a device principal with its own registry row, id and certificate, and the server, Home Assistant and the MCP see one logical size whatever the pixel density.

## accepts

- the display enrols with the panel's contract unchanged: signed challenge, claim, leaf certificate with CN the 32-hex id derived from its key (SEC-10), signed renewal; `start` carries `kind:"app-display"` and `board:"app-display"` (API test against the emulator build or a JVM client)
- its announce carries `kind`, `virtual:true` and `scale`, and the size is logical: surface pixels at 160 dpi (host test: 1080x2400 at 420 dpi announces 411x914)
- a display drawing at 2x publishes no heap, pool, cost or timing figure (host test)
- `kind` never widens authority: a registry row claiming `app-display` gets no verb or topic a panel lacks (API and matrix test)
- a display writes shared keys with the panel's stamp origin and has no letter of its own (host test)
- `scale` is 2 when density is 2 or more, else 1, and a user setting overrides it (not built: the POC stays at 1x until 2x is measured on a device); the logical size is the surface in 160 dpi pixels, so physical size follows density (host test: android/test/ScreenTest.java)
- the display's frame equals `render.wasm` at 1x, and at 2x each difference is traced to a named cause (pixel-parity host test, threshold set by experiment A1)
- the app is built from `android/` as C with the NDK plus a thin Java shell and ships as its own package, not inside the Capacitor management app (CI package test)
- a message of up to 4 MiB (64 B for each of the parser's 65,534 values) arrives whole, and the announce says that limit (`receive_max`); a larger one is skipped and, for a document, state or theme, refused as `dropped` with its `bytes` on its route's report topic; the link and what is shown stay (android_selftest.c, test_surfaces.py)
- a burst of large messages waits at the broker, not in the app's memory (android_selftest.c); a document of 1.2 MB is drawn on a surface as on the host (test_widget_picture.py) and seen on the app's screen and wallpaper (emulator_large_document.py, a lab run)
- `lumilang_deploy` sends nothing to a target whose limit a message passes, and names the limit; an app that announces none has 64 KiB (test_lumilang_deploy.py)
- the surface takes the device's size and the document's logical size follows it, not a fixed 480x480 (emulator test; `MainActivity` fixes 480x480 today)

## note

Experiment A1 (PR #1574, host figures, measured): the native LVGL build has 0 differing pixels against the panel renderer on three of the four documents compared (living_room, heatpump, music-player at 1x and 2x); native process RSS is 6.6 to 25 MB against 190 to 283 MB for the Chrome renderer process of the WebView route. Known bugs it found: the 64 KiB publish limit and the fixed 480x480 surface above.

Amends DEV-19's 'never derived from the display' for this class only: the figures there stand for a panel at 1x, and a display reports none. The renderer is the native LVGL build in `android/`, promoted from POC; the preview keeps `render.wasm`. Deriving scale from density, overridable by the user, is decided (concept T11); promoting `android/` is decided too (T10). Not yet known: whether lumilangcheck, uicheck and the MCP's budgets accept sizes above the five shipped panels (A1 checks).
