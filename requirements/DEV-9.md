# DEV-9 — Never leave the panel blank

## need

A blank panel is indistinguishable from a dead device and is the one
failure a technician cannot diagnose from the front. Every path — no
cache, bad payload, exhausted pool, unreachable server — must end in
something legible on the glass.

## accepts

- every failure path renders either content or a stated reason
- an empty widget tree is refused rather than displayed

## note

Since 2026-09-04 `lumilang_render()` (`lumilang/engine/lumilang.c`) has two orderings,
chosen by whether it can put the previous screen back, which it can when it
built that screen and retains its parsed tree (`s_doc_owned`, system heap).
Then the old tree is deleted first, removing CAP-1's double-tree cost; if the
replacement is refused, the previous document is rebuilt from the retained
tree and the refusal returned, and if that fails `reason_screen()` states both
errors. Otherwise the replacement is built beside the old screen, deleted once
the new one loads. Tested on the host tier: a 38-node keypad, then a 301-node
document that fits no pool, gave `ESP_ERR_NO_MEM`, `restored:true` and a
byte-identical tree dump. The screen object is new after a refusal, so
content, not identity, is the test. Orderings and restore: a fake-LVGL test until 2026-11-15 (records port: display-fleet#4178);
pixels stay `lumilang/test_layout.py`'s and `lumilang/uicheck.py`'s question.
