# PLG-30 — The operating system boots on a host, not only in QEMU

## need

Plugins have a fast host loop, but the operating system they all run inside
(`panel/main/`: boot order, the WEB-3 configuration handshake, Wi-Fi joining,
the panel's own screens, the store, the OTA watch) has the slowest loop and
least coverage: a change costs a configure, a cross compile, a link and a QEMU
boot, so it is changed without being run. The emulator skips it, booting
straight into the composed set, so the paths that exist only on hardware have
never run off a board; the first two bugs this tier found were of that kind.

The OS is not target-specific except its bindings, so a fourth host build
compiles `panel/main/` itself against doubles. The seam is `board.h` and the
shim headers, never an `#ifdef HOST`, or the sources tested are not the
sources shipped. A scenario is the state of the doubles when `app_main()`
runs.

## accepts

- in a tinylab, with no ESP-IDF, no QEMU and no X, one command compiles panel/main/ and runs app_main() to the point where the composed set owns the screen, in under 10 s cold and under 2 s warm
- the OS sources are compiled unchanged: no HOST conditional exists anywhere in panel/main, and a test fails if one appears
- panel_display.c and board_qemu.c are replaced rather than shimmed, by one file answering board.h out of the harness framebuffer, so the panel's geometry, density and shape are arguments
- the run writes the same PNG and the same @@W widget-tree dump `harness.py render` writes, from the same dumper, so lumilang/uicheck.py grades an OS screen exactly as it grades a plugin's
- `harness.py doctor` reports the OS tier: how many of panel/main's sources are compiled, which are replaced, which bindings are doubled and which of those reuse the real file
- a scenario decides what the board is - provisioned or fresh, with credentials or without, on a network that answers or one that does not, running an image on probation or a confirmed one - and the run reports, per boot, which of those paths it took
- an OS that stops and does not come back is reported as a result, with the state of LVGL's heap, rather than as a hang
- plugin/host/README.md gains an OS section stating what this tier still cannot see, growing the existing list rather than replacing it

## note

Built 2026-09-02; status `gap`. Found in the first hour, on paths the
simulator never takes. (1) A use-after-free from a replaced screen's timer:
fixed. (2) Not fixed: the three provisioning screens hold about 40% of the 64
KB LVGL pool, so the calculator keypad on 320x240 exhausts it and halts;
whether main.c may keep three screens resident is a product decision. (3) The
provisioning screens are unreachable at boot, because `plug_home()` follows at
once (against PROV-1). (4) `diagonal_mm` is never stored or loaded, so every
board lays out at 150 dpi. (5) 2026-09-07, `android/native/`: the samsung-tv
tile hung the panel on an inline SSDP search under the virtual clock; fixed by
a background dispatch on that build (20 s hang to 61 ms). Not run on a device.
Reopen on (2) and (3).
