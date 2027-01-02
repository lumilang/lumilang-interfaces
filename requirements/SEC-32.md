# SEC-32 — A document or script from outside can neither write into nor cover the panel's own screens, nor receive what is typed there

## need

A document from the store, a share, MCP, an AI or the server, and a Python app's script, must not change what the panel's
own screens show, take their presses or receive what is typed on them. The settings sheet and the navigation are
the way out, and the Wi-Fi screens take a password.

## accepts

- a layer reads none of the keys the device wrote (a tap's `set`, a script's `lumilang.set`) and writes none (its `drag` and `bind` are ignored and counted), so an app writing `bar`, `pill` and `hint` leaves the settings sheet its rows and Home and the navigation layer as the panel set it
- an eased sweep of the screen's document moves nothing in a layer, and a layer's patch never reads or retargets that sweep
- a script's write is refused while a screen loaded with `lumilang_load_local()` is up, and a script's emit is never reported `local`, so no `sys.` verb comes from a script
- local keys, the keyboard with its typing and a scroll position do not pass between a `lumilang_load_local()` screen and a document that arrived, either way, even when both have the same text
- a layer load closes a keyboard an arrived document opened, not one of a `lumilang_load_local()` screen, and typing never carries between a layer's field and the screen's
- no press reaches what lies under a layer that covers the glass, such as the app under the settings sheet or in the strip the sheet leaves free (`panel/test/test_system_screens.c` for all of the above)
- the Wi-Fi screens a person opened stay up whatever the app or the server sends, until back, home, "Not now" or an update takes the glass (`plugin/host/scenarios/system-screens-hold.yml`, `panel/test/test_ota_screen.c`)

## note

Risk surface: SURF-53 (docs/security/capabilities.md).
Proved on host tiers: the records build of LumiLang and the OS harness over panel/main.
