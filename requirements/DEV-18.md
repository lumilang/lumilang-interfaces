# DEV-18 — A panel announces itself on the broker, and its presence is a retained status backed by a last will

## need

The Home Assistant integration (display-fleet#975) discovers a panel from a retained `up/announce` and reads its presence off `up/status`; until now a live `up/health` was the only sign of life, and a panel that lost power stayed "online" for 180 s. Both belong to mqtt-link, which owns the one connection: the will is part of its CONNECT, and what the announce says (id, chip, version, whether lumilang-remote is composed in) is known to the image, not the screen plugin. The integration compiles one screen per panel size, so the announce says what glass the panel drives (pixels, density, shape, touch, colour) as the running board reports it. A server sending a newer LumiLang feature to an older image gets a refused document and a version string says nothing reliable about features, so the announce lists them. Panels may only write under `disp/<id>/up/`.

## accepts

- the CONNECT carries a last will of `offline` on `disp/<id>/up/status`, retained at QoS 1, and every connect publishes `online` there the same way
- every connect publishes, retained at QoS 1, `disp/<id>/up/announce` as `{"v":1,"id":<id>,"model":<chip target>,"board":<board>,"fw":<running version>,"lumilang":1,"remote":<lumilang-remote in the set>,"brightness":<the board dims (DEV-47)>,"display":{"w":<px>,"h":<px>,"dpi":<int>,"shape":"rect"|"round","touch":<bool>,"color":"rgb565"|"mono"|"other"},"caps":[...]}`, before `online`
- `up/health` carries `fg`, the id of the app in front (`launcher` on the home screen), appended by DEV-14's rule so a small buffer still gets a complete line without it; Home Assistant reads it to say what holds the glass (`panel/main/ctrl_channel.c`, seen on QEMU)
- `up/health` carries `present` (`active`, `dim` or `off`) and `present_s`, the seconds it has held, published when the state changes and on the health tick, so a document pushed to a panel that is off is told from one that never arrived (`panel/main/ctrl_channel.c`; seen on QEMU esp32c3, not on glass)
- `caps` lists the LumiLang features the image carries, sorted: `drag` and `drag_zones` (UI-57), `image` (UI-60), `mdi` (UI-63), `swipe_set` (UI-53), `theme` (UI-61), `setup_pxa` and `setup_pxby` where the setup line takes `pxa` and `pxby` (HW-95), so a server sends them only to a panel announcing them; an announce without `caps` means none
- `tools/lumilangcaps.py` generates `caps` from the `@lumilang-cap` markers in the sources `PANEL_SRCS` compiles, and CI fails a list that is not regenerated
- `caps` ends with `"i2c"` and `"uart"` where the image carries the capability and the board lends a port, however long the LumiLang list is; a list the announce cannot hold whole is logged and sent without the ports, never cut (`panel/test/test_control_announce.py`, host tier; on a board unverified)
- `display` is the running board's: width and height as LVGL drives the panel, `color` as the glass shows it (`mono` on e-paper, which LVGL draws in L8), `dpi` and `shape` as lumilang lays documents out, `touch` true only when a pointer device is registered
- `board` is the board id the probe stored; a panel with no stored board (the emulator has none) omits it
- a deliberate stop publishes `offline` itself, since its clean DISCONNECT cancels the will
- an `online` the broker has not acknowledged is published again with the health tick, never by a sleeper, whose `sleeping` stands (host test over mqtt-link)
- a version or target that does not fit its field is left empty, and a board or display that does not fit is left out, never cut; the announce is read on the UI task, never the MQTT task

## note

Seen on the host double (will registered, announce and status
retained, `online` again on reconnect, `offline` on stop) and on
QEMU against the fleet broker, where killing the emulator had the
broker retain `offline`. `display` and `board` seen on the host
double and on QEMU esp32c3: 320x240, 167 dpi, rect, rgb565, and
`touch` true since the emulator registers a pointer; `board`
omitted there. Not yet seen on glass. `caps` seen on the host double and in a
real esp32s3 link; not yet on QEMU against a broker. Decided 2026-10-10, name
not built: `id` is the key-derived 32-hex id of SEC-10, the same on every
topic and in every announce; a panel has no key and so no id before its
first link, and none stands in for it (no shorter local id, no MAC, no chip
id). The announce also carries the friendly name as `name`.
