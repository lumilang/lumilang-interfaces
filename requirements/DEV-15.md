# DEV-15 — The renderer's device log lines are numbered, and the host prints their text

## need

Every warning the renderer logs is prose, and prose is flash: each
ESP_LOGx call site carries its whole sentence in the image, whether or
not anybody ever reads it. A number costs a few bytes; the sentence can
live on the host, which is where a person reads it anyway. So on a
device a renderer message prints as `F<n>` followed by its values, and
a host build (the harness, the render tools, the tests) prints the
sentence itself - which keeps every host test that reads a warning
reading the same text. The values still travel: SPEC.md section 10's
"ignored and named" is kept by the key span the line carries, not by
the sentence around it.

## accepts

- every ESP_LOGx call in lumilang/engine/lumilang*.c and lumilang_*.inc goes through lumilang/engine/lumilang_msgs.h's numbered table, and `python3 tools/lumilanglog.py check` refuses a raw one, an id used twice, or a message whose device format is not its text's own conversions
- a device build (ESP_PLATFORM) carries the device formats, not the sentences - checked with `strings` on a real esp32s3 build, which finds none of the table's texts
- the host tool `tools/lumilanglog.py` turns a device line back into the host build's exact text for every message in the table, checked by feeding it each message formatted both ways
