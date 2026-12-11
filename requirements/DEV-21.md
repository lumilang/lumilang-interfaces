# DEV-21 — The panel never crashes: a limit is a refusal, and every stack is sized from a bound

## need

The owner ruled on 2026-10-03 that the panel must never crash, and that if not
crashing is a surprise it belongs in the register. Two pull requests that day
treated a crash as a risk to watch on glass (display-fleet#1500, #1501). A
panel that resets loses what is on the glass and any transfer in flight, and
looks like a broken product. So "does not crash" is a constraint, not
something each PR re-argues, and a change that adds a way to crash is refused
like one that breaks a test.

A crash is any reset or halt the firmware did not decide on: a panic, abort or
failed assert, a stack overflow, a task or interrupt watchdog, an
out-of-memory halt, a load or store fault. A deliberate reboot is not one; a
power loss or brownout is reported, not counted.

## accepts

- **A limit is a refusal, never a halt.** Running out of memory, an oversized or malformed input, or a full pool or table is refused, logged and freed (CAP-6), and the screen keeps the last thing that worked (DEV-9)
- no path in our code ends in `abort()`, a failed `assert` or `ESP_ERROR_CHECK`; where a library halts by design (`LV_ASSERT_MALLOC`) the condition is prevented before the call, and the prevention is tested
- **NVS that cannot start is not a crash.** On ESP-IDF's two recoverable `nvs_flash_init` answers (`ESP_ERR_NVS_NO_FREE_PAGES`, `ESP_ERR_NVS_NEW_VERSION_FOUND`) the panel erases NVS once, writing back its Wi-Fi credentials and identity where a read-only mount still reads them, logs it, and says on up/log and in health until its next broker connection whether they were kept
- any other answer, or a failed retry, leaves the panel running and never restarting: not set up with needcfg naming NVS, setup lines refused, the bench's screen naming it, health carrying `nvs_error` (QEMU esp32c3 and esp32s3)
- **Every stack is sized from a bound, with margin of at least 25%:** a static bound (`-fstack-usage` over its call tree, indirect calls given an explicit allowance) or, where a library prevents that, the worst measured path on the real target with the path named
- **`setup restore` fits the setup task's 6 KB stack with 25% to spare:** `tools/stackbound.py` bounds it on CI's esp32s3 build from `panel_setup.c`'s console task down to the swap's NVS writes, NVS's own depth measured on QEMU esp32s3 and stated; on QEMU esp32c3 and esp32s3 a restore swaps the stored configurations and restarts into the other one
- each task's remaining stack is reported where the glass can be read, and FreeRTOS's stack-overflow check stays enabled so a wrong bound fails loudly
- **Untrusted input cannot crash it.** Every parser of network input (documents, state and patches, theme messages, the OTA manifest and push, control verbs, plugin packages) is run under AddressSanitizer and UBSan on the host and fuzzed; a finding is a P0 bug
- **A recursion over input has a cap.** A parser or walker recursing per nesting level refuses input past a fixed depth before it recurses deeper; `tools/stackbound.json` `levels` holds a level's cost so depth times level stays inside the task's bound, and the screen that is up stays up
- A JSON message outside a LumiLang document reads 16 nested levels and refuses 17 (json-stream, PLG-133); `plugin/test/test_json_stream.c` holds both sides
- `lumilangcheck` refuses the same depth by the same count, and a test holds the two counts equal on every document
- **The deepest accepted document leaves 25% of the LVGL task's stack free**, measured on the real target's code (QEMU esp32s3, PSRAM tier) on the worst shape the format accepts at that depth
- **A crash that happens anyway is seen.** After a reset the panel reports why (`esp_reset_reason()`, in up/health as `reset`) and, for a fault, the backtrace on up/log once back online; a fault reset is a P0 bug, not noise
- **Evidence:** a glass run of at least 24 h of normal use, including OTA, document pushes, settings and drags, ends with zero fault resets

## note

Status 2026-10-03, read from main. Met: the renderer refuses documents and
pools by budget (CAP-1, CAP-6) and keeps the screen (DEV-9); `luminode.c` and the
template expander are fuzzed under ASan/UBSan; up/health carries `reset`. Met
in QEMU, not on glass: a fault is seen after the reset
(`panel/main/crash_report.c` keeps kind, task, PC, backtrace and version in
240 B of RTC memory and publishes one `fault:` line; `tools/backtrace.py`
decodes it). Met 2026-10-04: input recursions on the LVGL task are capped and
mirrored in lumilangcheck (widgets 14 levels, component scopes 32 JSON levels,
expressions 8, cJSON 16); the worst 14-level shape leaves 28% of the stack
free. Not met: no task stack is sized from a written bound or reports its
high-water mark; `LV_ASSERT_MALLOC` halts on allocations CAP-1 does not
pre-check; theme messages, the OTA manifest and control verbs are not fuzzed;
no 24 h glass run.

