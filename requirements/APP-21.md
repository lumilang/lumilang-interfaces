# APP-21 — A stored Python app with the network grant renders its own screens in every Android APK

## need

An appliance remote written in Python has several screens. On a phone such an app should replace its own screen with
`lumilang.render()` and read it with `lumilang.document()` without the developer APK, and get no more by it than its grant
gives: a server's document or an app without the grant gains nothing.

## accepts

- `mkapk.py` builds every APK with `PANEL_PYTHON_SESSION`, which lends the session the renderer; no board build names it (`tools/test_store.py`)
- a granted app's `render()` shows its document, `document()` reads it back, the app keeps running, its later `set()` calls show and a tap on the rendered screen reaches its `on()` handler (`plugin/test/test_cap_python_app_render.c`)
- a refused render raises ValueError, the screen before it stays and the app keeps running (same test)
- the `script` of a document an app rendered is not run (same test)
- leaving the app stops it, and no render it had queued lands on the next screen, another app's included (same test)
- a script without the grant has neither `render` nor `document`, while an app's grant is lent too (same test)
