# SEC-20 — The panel acts on its privileged verbs only from the screens it ships, never from a document that arrived

## need

The panel's `sys.` verbs drive the device: restart, Wi-Fi and network setup, an OTA check, lock, navigation. Its own screens (settings sheet, Wi-Fi, lock, clock, bar) send them, and they are drawn by the same renderer as a store, share-link, MCP or AI document. A hostile document that draws one innocent button with `on.tap: "sys.restart"` must reach nothing (hardening spike 2026-10, finding F3). The verbs are this firmware's, not LumiLang's: another host names its own, and the Home Assistant remote screen is a different app that acts on none of them. So LumiLang stays verb-neutral and says only where a document came from; the host decides.

## accepts

- every LumiLang event carries `local`: true only for a document loaded with `lumilang_load_local()`, `lumilang_layer_load()` or `lumilang_load_parsed_into_local()`, from any trigger (tap, hold, change, bound emit, swipe, drag); a layer answers for its own document, an app sending a local document's text verbatim is rebuilt as its own, and an app's state cannot patch a local screen (`panel/test/test_lumilang_guard.py`, corpus document `ac_sys_verbs`)
- LumiLang (format, engine, lumilangcheck) gives no verb a meaning: every verb reaches the host unchanged
- the panel firmware drops a `sys.` verb from a document that is not local before any handler, counts it and logs it (`@@VERBDROP`); its own screens are loaded local and keep working; on QEMU a tap on the corpus document's button reaches no handler and the settings sheet's rows still do

## note

Destructive verbs (restart, Wi-Fi, network setup, OTA) are therefore unavailable to documents from outside entirely rather than confirmed; the built-in screens are unchanged. A capability model for these verbs was considered and deferred (owner, 2026-10-13).
