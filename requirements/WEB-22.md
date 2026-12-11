# WEB-22 — An internal build tells a browser or emulator test where every touch surface is; nothing published carries it

## need

A test that presses a rendered screen has to know where to press. Reading pixels or hand-typed coordinates breaks with every layout change, and a second hit model in the test drifts from the renderer's. So an internal build of the renderer (firmware under QEMU, the host harness, render-debug.wasm) states the current screen's touch surfaces itself, from the renderer's own hit search (the record tree's `lumilang_tree_hit_debug()`, which presses nothing; the model WEB-9 ports and `uicheck.resolve()` keeps), every time they change; the browser test turns them into elements it can press with real touch input, and a QEMU test reads the same statement off the console. It is a debug capability, so it lives in the private repository (`lumilang-mcp/debug/`) and the public repositories keep only neutral seams the module registers into: `lumilang_built_hook`, the debug hooks' hit search, `PANEL_DEBUG_MODULES`, a `lumilangframe` event and `startPanel`'s `onOutput`. A published build contains none of the module's code.

## accepts

- with `PANEL_DEBUG_MODULES` naming the module, every surface the example corpus renders at 320x240 and 800x480 resolves, by `uicheck.resolve()` at its stated press point, to itself, and every uicheck target reachable at its anchor is listed (`lumilang-mcp/debug/touchsurf/test_touchsurf.py`)
- in headless Chrome over the docs site, every tap, hold and change surface of two examples is selected by its overlay element and pressed with CDP touch input, and the renderer reports its verb; the overlay takes no pointer (`test_overlay.mjs`, run by `docs/verify_edit.sh`; `verify_press.mjs` finds Stop this way)
- the shipped esp32s3 image, render.wasm, its 2x, metered and reference twins and the docs site carry no `@@TS` and no overlay: CI fails the panel job and the Pages publish otherwise; without the module the panel's cost is the hook alone (a pointer and a test)
