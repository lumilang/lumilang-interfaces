# OTA-14 — An accepted update gets the memory the document held, and a failed one puts the document back

## need

Pushes have stalled and failed on boards. While an update writes, the
document on the glass keeps its widgets, trees and caches and keeps
patching. So once an update is accepted, and before its first byte is
written, the document and everything LumiLang keeps for it are let go and a
one-label indicator takes the glass until the board restarts; a failure
says so and the document comes back.

## accepts

- the store install (panel_ota.c install()) and the broker push (panel_ota_mqtt.c do_begin()) each clear the glass after the update is accepted and before esp_https_ota_begin() / esp_ota_begin(); a check that finds nothing to install clears nothing
- the clear deletes the screen and the settings sheet, logs that the app's local values and scroll positions go with it, frees the retained document, state, scopes, unheld icons, kept masks and LVGL's image cache; until it is undone every LumiLang render is refused (ESP_ERR_INVALID_STATE) before the document is parsed (host: panel/test/test_ota_screen.c)
- the indicator is one LumiLang-drawn label on the themed ground, in a compiled-in font, with no image; on e-paper its text changes only at 0, 50 and 100 %
- a failed or aborted update, or one without progress for 2 minutes, shows the failure for 3 s; then the app's view renders again if it was up (a server document is asked of the broker again), else the home app opens (UI-213), and the indicator is deleted; a successful one shows no failure before its restart
- the failure still goes up as before
- every broker push and every store install a person asked for clears the glass; an unattended store install clears it once per version, so the watch retrying a failing download every minute leaves the app up (host: ota_screen_store_clears)
- the panel logs internal free, internal largest block and PSRAM free before and after the clear
- on a deep-sleep e-paper panel an update draws at most one "updating" frame and no percent frames, and the render after the restart is the only other refresh (the code draws no frame on a sleeper; no host test)

## note

On a bench image the console verb OTASIM begin|pct N|fail drives the
same calls an update makes, so QEMU measures the clear without a
network.

2026-10-12, QEMU, a 145-node document (24 rows of 4 labels and a bar)
over the launcher. esp32c3 (no PSRAM): LVGL pool free 52,868 -> 91,636 B,
internal heap free 136,980 -> 139,516 B, largest internal block 102,400 B
before and after. esp32s3 on qemu-system-xtensa with quad PSRAM
(PANEL_PSRAM=quad): the pool is in PSRAM there, 52,868 -> 91,664 B free,
PSRAM heap +2,544 B, internal heap 272,247 B before and after. So where
documents live in PSRAM the clear frees no internal RAM; it stops the
renderer and frees the pool and PSRAM. On both, OTASIM fail brought the
launcher back after 3 s. Not seen on glass, nor on e-paper.
