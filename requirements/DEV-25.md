# DEV-25 — The announce says which size classes the panel lays documents out in

## need

On 2026-10-03 the owner wanted Home Assistant to send a panel a document with the `when` patches of the size classes that panel is in already applied, and the others dropped. On the memory study's corpus that saves a document like kusama 52 KB of heap on the 3.5" board, and two documents fit within the budget only with it. A server can do that only when it knows the classes the panel itself resolves (UI-5, UI-7). It cannot work them out from the size and density it compiles for: Home Assistant lets the user override the glass, `round` is not a function of the resolution, and the 42 mm and 100 mm boundaries are the panel's to move. SPEC §4 says the device "declares it in its manifest", but no message carried them; the render report says them only after a document has been drawn.

## accepts

- `up/announce`'s `display` carries `"classes"`: the classes this panel lays every document out in now, comma-separated in the order a render's report writes them (`"regular,landscape"`, `"round,compact,landscape"`).
- They come from the same rule as `lumilang_report_t.classes`. `lumilang_display_classes()` and `resolve_classes()` share `classes_of()`, and the lumilang host test checks both against every board geometry it already grades.
- They are known before any render: the announce never waits for a document to say them.
- They follow the glass. A panel that turns without a restart (`panel_orient_apply()`) announces again, retained, within one health interval (`MQTT_LINK_HEALTH_S`). An unchanged glass is never announced again.
- The announce never cuts them. mqtt-link's `display` buffer holds the longest display a board can state with every class it can be in at once (four-digit sizes, round, `round,regular,wide,landscape`), and its host test announces exactly that.
- A display that cannot say them (no display yet) omits the key. A server reads a missing `classes` as "not known" and sends every patch.

## note

Built 2026-10-03 for lumilang-ha's board pass (the publish-step
optimiser): it applies the active patches only when an announce
carries `classes`, and sends again when they change. Seen on the host
doubles (lumilang algorithm test, mqtt-link tier 1); not yet on glass.
