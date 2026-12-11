# DEV-49 — Experimental: an agent runs MicroPython on an armed dev panel and reads everything it prints, nothing dropped

## need

An agent developing against a real panel (the dev MCP, display-fleet-private) needs to send MicroPython source, run it
with the panel's own capabilities (`lumilang`, `lumilang.http` with auth and custom headers, `lumilang.i2c`, `lumilang.render`), and
read back everything the script prints. Source, stdin and output may be large. The contract is
docs/architecture/dev-python-session.md; this requirement is the panel's side of it. It is dev-only by construction:
compiled in only with `PANEL_DEV_PYTHON=1`, armed for at most an hour (locally or over the broker, owner decision
2026-10-22), and refused without both.

## accepts

- `PANEL_DEV_PYTHON` unset: every firmware source this adds to compiles to what it was. The `#if PANEL_DEV_PYTHON` regions removed, each changed file is byte for byte its base, and `cc -E -P` of cap_python.c, python_vm.c and lumilang.c (with PANEL_PYTHON=1) is identical to the base's. genembed.py makes the same embed package. plugc composes no `dev-python`
- `PANEL_DEV_PYTHON=1` composes `dev-python` on a PSRAM tier only, and plugc refuses it beside `PANEL_OTA_KEY`: a signed image never carries the session
- unarmed, every `PY*` line is answered `refused` `{"why":"not armed"}`; `devpy=<1..60>` on the setup line (console, page or dn/setup/line) or `PYARM <minutes>` on dn/ctrl arms for that many minutes, 0 disarms, a reboot disarms
- `PYRUN`/`PYSRC`/`PYGO`/`PYIN`/`PYEOF`/`PYACK`/`PYSTOP`/`PYSTATE` and the `up/py` events as the contract states: a source up to 131072 bytes, in order (a chunk ahead is not taken, a repeat adds only its new tail), its length and sha256 checked at `PYGO`; stdin refused past 4 chunks beyond the last ack; `seq` from 1 per session with no gap while the link holds
- `print()`, `lumilang.write()` and tracebacks go to a 128 KB PSRAM output ring and block while it is full; `stalled` once after 2 s blocked, `done` `stalled` after 60 s without a `PYACK`, `PYSTOP` ends it at any time; no byte is lost over a multi-MB print; a link drop with events in flight is said as `gap`
- the session runs on a worker task of its own, never the UI task; 15 s per blocking call and 60 s of interpreter time per `PYRUN`, time blocked in print not counted; over either, `done` `budget` names the bound
- a run gives back what it took: its worker and http tasks and its literals end with it, and its source, both rings and the sent table once it ended and every event is acked; while the dev transport is up only the session's state stays (`test_cap_python_dev.c` release)
- `lumilang.http.request()` with a headers dict, bearer or basic auth (a URL's userinfo becomes Basic), a streamed body from an object with `.read`, and `Response.read(n)` streamed through a 4 KB ring: a 5 MB answer and a 2 MB upload pass whole; no secret appears in any event or log line
- a Response owns what it received: once a later `request()` has ended its transfer, or the body ended short, `read()` raises `OSError` with the bytes delivered after those are read, never `b""`
- `lumilang.i2c` is the PLG-104 adapter under the grant from `PYRUN`; an address outside it is denied; the session's handles close at its end
- `lumilang.render(doc, state=None)` loads a dict or JSON text through `lumilang_load()`; a document it refuses, or one with unknown node types or properties, is a `ValueError` with the reason and the previous document stays; `lumilang.document()` returns the document up as a dict
- after a `lumilang.render()` the screen shows its `state` and the document's defaults: a value `lumilang.set()` or a tap wrote before it, in this run or an earlier one, no longer shows or reads, also when that document was already up (`test_cap_python_dev_render.c`)
- a dev run's rendered document stays up after the run: the app in front closes as for an app switch, so it draws nothing over it and takes none of its taps; BACK returns to it. A refused render, or a store app's own, closes none (`test_cap_python_dev_render.c`)
- a document's script and a session never hold the interpreter at once: a document's script is refused while a session runs, and said
- a session has no `eval` or `exec` (NameError), as no image has them, so a script proven in a session meets the same builtins as an app (PLG-102) (`test_cap_python_dev.c` compile_text)
- host tests: plugin/test/test_cap_python_dev.py (real MicroPython, libcurl against a loopback server, the mock I2C bus, lumilang.c over the mocked LVGL) and mutants of the arming, sha256 and window gates, each caught; the setup line's `devpy=` in test_setup_door.c, compiled with and without the macro

## note

QEMU esp32s3, quad PSRAM, 2026-10-23: `panel/test/qemu_dev_python.py` passed against a `PANEL_DEV_PYTHON=1` image
(launcher, mqtt-link); its cases name what it covers. Each session's 1 MB heap was returned and internal RAM stayed
flat. QEMU has no plugin bus, so a granted address is unread. A QoS 1 resend may repeat a `seq`, which the consumer
drops. Not run: glass, and multi-MB sizes (host only).
