# FMT-1 — LumiLang — the panel description format

## need

A wire format this project owns: no coordinates, so one document is
correct on panels of different sizes; validatable before it is sent, so
a bad document never reaches a device; and mapped onto LVGL's MIT C API
rather than the separately-licensed LVGL XML Specification. Unknown
types, properties and versions degrade visibly and are reported, never
dropped in silence.

## accepts

- one document renders correctly at 320x240 and at 800x480
- a document with absolute coordinates is refused by the schema
- a document exceeding the device's node budget is refused before sending
- the device reports every id it built, and every type it did not understand
- removing LVGL leaves the format intact
