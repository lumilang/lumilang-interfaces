# DEV-32 — A panel whose board file declares a temperature and humidity sensor reads it every minute and publishes it on up/env

## need

The owner asked on 2026-10-08 for temperature and humidity to work now on the NM-EPD-420. Home Assistant should get the
room's temperature and humidity from the panel as sensors, with no screen refresh: an e-paper redraw costs seconds and
wear, so the reading is published and a screen shows it only when a document binds it. A board that declares no sensor
must pay nothing: no timer, no bus, no pin. The sensor's rail is switched, so it is powered only while sampled.

## accepts

- on a board whose file declares `driver: aht20` (HW-47) the panel starts one esp_timer chain: rail on, 100 ms, status read (a not-calibrated sensor is sent the init command up to twice), trigger, 80 ms, 7-byte read, rail off, 60 s; a board with no declaration starts nothing (`panel_env_row()` is NULL)
- a frame still converting or with a bad CRC-8 (0x31, start 0xFF) is a miss; one miss keeps the last reading, two in a row drop it, so a dead sensor goes quiet instead of publishing a stale value; the rail is off after every cycle, hit or miss (`panel/test/test_panel_env.c`)
- RH = raw/2^20*100 and T = raw/2^20*200-50 in integer hundredths, rounded; tested on 25.00 C / 50.00 %, -10.00 C / 100.00 % and refusals, against CRCs computed apart from the code
- the reading is `{"temp_c":22.41,"rh":41.20}` on retained QoS 0 `disp/<id>/up/env`, at the health cadence, by mqtt-link through `cap_control_env()` (cap_control 1.11); with no reading nothing is published (`plugin/plugins/mqtt-link/test_mqtt_link.c`)
- no task and no heap: one esp_timer chain, one 32-bit reading word; esp32s3 .bss +64 B, .text +1.6 KB, .rodata +0.6 KB measured on launcher+plugin-manager+clock-faces+mqtt-link+lumilang-remote
- the first reading and each recovery are logged once (`env: AHT20 ...`); no log line carries anything else

## note

Status `next`: host-proven only. The bus, the rail and the sensor have not been seen on glass; `reqtrace` leaves `glass:`
empty until a boot log with the first reading is recorded. A document cannot bind the reading yet: that is a LumiLang
globals key (`g.env.*`) in lumilang-tools, not built here. HA-64 is the Home Assistant half.
