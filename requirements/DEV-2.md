# DEV-2 — Render a UI received at runtime

## need

The device ships with no layout. It accepts a UI description over the
link and instantiates native widgets from it.

## accepts

- a screen pushed to the device renders without a rebuild of the firmware
- build time for a ~15 widget screen stays under 25 ms

## note

`ui-client/` was deleted on 2026-09-04 and this entry's only marker went with it. It is re-anchored to `lumilang_render()` in `lumilang/engine/lumilang.c`, which instantiates a widget tree from a document string the firmware did not compile in, and `run_lumilang()` in `panel/main/sim_control.c`, which pushes one in over the console. The first accepts line said "pushed as XML", D2's mechanism, and D2 is `obsolete`, superseded by FMT-1: the line now names the property, not the format. The status is `gap` because the delivery half is bench-only: `LUMILANG` is a weak symbol made strong in `sim_control.c`, built only under `PANEL_SIM`. A board's way to be given a document is the store, a composed set inside a new image (PLG-1, PLG-5, OTA-3), the rebuild this entry rules out. It closes when something pushes a document to a board, the same moment PRO-1 does (LAB-13).

