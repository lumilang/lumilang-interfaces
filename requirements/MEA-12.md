# MEA-12 — The frame-timing capability is off in every CI and release image and on only in a lab build

## need

Debug and test capabilities never reach a published artifact (the CI images on Pages, release firmware, the
spec). A verb that forces frames and reads the cycle counter is such a capability, so it has to cost an image 0 B
when off, live in the private repository, and be switched on by one build option, never by a chip or tier test.

## accepts

- the stamp seams in the engine, the display and the control channel expand to nothing unless LUMILANG_FRAMEBENCH is defined, and PANEL_FRAMEBENCH (the path of the private module) is the one switch that defines it and links the module (`tools/framebench_check.py check`)
- an esp32s3-4mb, esp32c3-4mb and esp32p4 image built with the switch unset equals the image built before this change in text, data, bss and md5 of each touched object [chip]
- the same three images built with the switch set grow by a flash and RAM figure the report states per chip [chip]
- a module that names the stamps it reads (`LUMILANG_FRAME_MODULE_READS`) is built with those alone, a module that names none with every stamp, and a build that drops a stamp a module reads fails [chip]
- the verb's name and the module's symbols are absent from a default host build and from render.wasm, and the published-image and site greps of WEB-22 name the module's mark `framebench-module`
- the host harness's `--frame` option exists only in a build made with the switch

## note

Module: lumilang-mcp/debug/framebench/framebench.c in the private debug repository; its pin in this repository follows its
own merge (submodules skill, rules 1 and 3).
