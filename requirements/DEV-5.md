# DEV-5 — The device reports what it actually built

## need

LVGL's XML parser accepts malformed input and reports success — four of
five bad payloads rendered a blank screen and claimed to have worked.
"Rendered" is therefore only true if the device names back what it made
and the server agrees.

## accepts

- after a screen is built the device sends the widget names it created
- a payload producing an empty tree is refused, not displayed

## note

`ui-client/` was deleted on 2026-09-04 and this entry's only marker went with it. Half of it is satisfied in panel and half is not, so it is re-anchored and moved to `gap` rather than dropped. The second accepts line holds in shipping code: `lumilang/engine/lumilang.c` returns `ESP_ERR_INVALID_RESPONSE` for a document that built no nodes ("refuse to show nothing"). DEV-9 owns the never-blank property; this is the refusal itself, annotated for both. The first does not hold: `run_lumilang()` in `panel/main/sim_control.c` answers a render with `nodes`, `classes` and `unknown_types`, a count and a complaint, not the names. `lumilang_report_t` deliberately stopped carrying a second copy of every node id (CAP-1 comment in `lumilang/include/lumilang.h`). The names are readable only when something asks: `lumilang_dump.c`'s `TREE` prints an `@@W` line per widget on demand (LAB-13). A device that answers an interrogation does not report to the server that composed for it, and there is no server yet.

