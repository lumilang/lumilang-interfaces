# FMT-12 — The LumiLang engine builds with no platform or panel header on its include path, and integrations reach it only through lumilang/include

## need

LumiLang ships on more than one platform only if its engine names none. Today's ESP-IDF build is one integration; a
host, a browser and a second board are others. What a platform owes the engine (memory classes, a thread id, a
log line, a cache policy) is one header of link-time functions, `lumilang/include/lumilang_port.h`, and what firmware
calls is `lumilang/include`. Without a gate, the next `#include "esp_heap_caps.h"` in an engine file passes every
existing check.

## accepts

- gate A: `tools/enginecheck.py check` compiles every source `lumilang/engine/sources.cmake` lists with
  `lumilang/include`, `lumilang/engine`, LVGL and LwJSON alone on the include path, and fails an engine or
  `lumilang/include` file that includes an `esp_*`, `freertos/` or `zephyr/` header or names `ESP_PLATFORM`; a header
  still taken from elsewhere is a line of its `ALLOWED`, which only shrinks
- gate B: `panel/`, `plugin/` and `android/` include only `lumilang/include`; `lumilang_debug.h` only in debug and host builds
- CI runs both (`os-e2e`); `enginecheck.py selftest` proves the scan refuses a planted include
- `lumilang/ports/esp-idf` and `lumilang/ports/host` each implement the whole of `lumilang_port.h`
- the engine holds no screen of a panel's own - no boot, settings, pairing, lock or clock screen - and no list of a panel's files; what draws a clock face or a door lock there is an example like any other (planned: `tools/enginecheck.py` fails on such a list; today by review)

## note

Stage 2 of the separation plan turns gate A on; gate B arrives with the panel's move to the public API.
