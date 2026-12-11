# DEV-28 — A panel says what it is made of on a retained up/device, apart from what changes while it runs

## need

On 2026-10-08 the owner asked what general information the panel reports over MQTT (display details, colour support such as RGB 888/565 or 1-bit) and wanted it improved with the valuable information added. The announce (DEV-18) is kept small for Home Assistant's discovery and says the glass only as size, density, shape, touch and `rgb565|mono|other`. Nothing a server, the page or a person debugging a board reads says which controller and bus drive it, what the controller is sent (an ILI9488 is sent RGB666, e-paper 1 bit), how the draw buffers are laid out, which DMA guards an RGB board runs, how much flash and PSRAM the chip has, or where its configuration came from. Each was a serial cable or a guess.

## accepts

- Every connect publishes, retained at QoS 1, `disp/<id>/up/device`: one JSON object, `"v":1`, after the announce and before `online`, built on the UI task (`panel/main/device_info.c`, filled by `ctrl_channel.c`'s `ctrl_device()`).
- Sections `board` (stored id; absent on the fallback), `cfg` (`serial` a setup line, `page` the page's NVS image, `mqtt`, `stored` = the probe or an older image, `fallback`, `bench`), `chip` (`target`, `rev`, `cores`, `mhz`, `idf`) and `backlight` = `none|switch|pwm`
- `mem`: `flash_kb` from the flash chip's JEDEC id, `psram_kb` and `psram` = `octal|hex|quad|none` from the PSRAM that initialised, `emb` from the eFuse package bits, `pool_kb` the UI pool (LVGL's); `touch`: `ctrl`, `kind` and `points` for a controller this tree knows, absent with no touch bus
- `display` identity: `ctrl`, `bus` = `spi|i80|rgb|dsi|virtual`, `w`, `h`, `render` = LVGL's format, `wire` = what the controller is sent, `bits` on the glass, the flags `bgr swap invert swap_xy mirror_x mirror_y` present only when set, `shape`, `inset`
- `display` size and refresh: the stated `w_mm`/`h_mm`/`diag_mm`, `dpi`, `pxa` the stored pixel aspect (1000 when square), `pxby` = `off|stretch|ppa` as the flush runs it and `pxby_why` = `aspect|bus|buffers|ppa|chip` only where it is not what the line asked for (HW-95), `refresh` = `instant|epd` with `partials` between full refreshes
- `display` turn (HW-70): `rotation`, `rotate_by`, `rotate_set`, `rotate_modes`, and `rotate_why` = `bus|ppa|controller` only where the choice ran as another path
- `display` buffers: `buf` = `partial|full|direct`, `bufs`, `lines`, `buf_mem`, `pclk` on RGB/DSI, `bb` and `rgbrst` on RGB
- Static facts only. What moves while the panel runs stays on `up/health` (which gains `heap_int_min`, the internal arena's low-water mark, and `lv_max`, the LVGL pool's peak, appended after `fg`) and `up/input`. A live turn changes `w`, `h` and the mirror bits, so the object is rebuilt each health interval and sent again, retained, only when it changed.
- `DEVICE_INFO_MAX` (1072 B) holds the widest object a board can state, every string at its 31-byte cut and every section and flag present, and nothing is cut: a buffer too small gets false and an empty string, and the panel says once on the console that it did not publish
- mqtt-link holds the object in one allocation of twice that size, PSRAM where there is some, none in `.bss`
- A stored string (board id, controller names) is reduced to printable ASCII without `"` or `\`, so the object always parses.
- Nothing identifying: no MAC, SSID, password or address; the board fingerprint is its own topic (`up/fingerprint`, HW-34..HW-39, probe/FINGERPRINT.md) and is not repeated here.
- The announce stays as DEV-18 states it; its `color` is now the glass's: `mono` on e-paper, which LVGL draws in L8.
- `panel/test/test_device_info.py` builds the object for an i80, RGB, SPI, round, e-paper, no-PSRAM C3, DSI and bench board, a hostile-string one and the widest one; each parses, carries its class's fields and fits; every shorter buffer gets false and an empty string.

## note

Not on the device: SD, speaker, sensors and battery are in the board
files but not in the stored configuration, so a panel cannot say them
honestly yet; the e-paper keys arrive with #1848 (HW-33); frame-time
percentiles are a window and would belong on `up/input`.
