# MEA-22 — LumiLang-minimal measures what the engine and the LVGL it needs cost alone, per chip, with one command

## need

The minimal system requirements of LumiLang were not known: every flash and RAM figure was of a panel image, where the
firmware is nine tenths of the bytes and the engine's own share moves with unrelated changes. Work on the engine's size
needs one image that holds the engine, the LVGL it calls and nothing else, built the same way every time, so a change
can be judged on it and the floor can be lowered step by step.

## accepts

- `lumilang/minimal/` is an ESP-IDF program of the engine with every optional part out (UI-208), LVGL with every capability flag off and no face of its own, a stub display, and `minimal.lumi.json` (two labels, two buttons) read from flash; it links no Wi-Fi, broker or panel code
- `python3 tools/lumilangmin.py measure` builds it for esp32c3 and esp32s3 with the optimisation the chip's shipped image sets and with -Os, runs each under QEMU with `-icount`, and prints three records per chip: `minimal_flash`, `minimal_flash_size` and `minimal_ram`
- flash is the code, read-only data and initialised data of LumiLang's and LVGL's objects in the link map (`tools/lumilangcensus.py`, `tools/lvglcensus.py`), with parts for code, data and faces of each
- RAM is LumiLang's and LVGL's `.bss` and `.data` from the map, the pool's own block left out, plus the pool's peak and the peak of the heap taken after the level before `lv_init()`; the program's own static RAM and the task's stack are reported apart, in `--details`
- the program builds, draws, patches and taps the document and prints each step's instructions and frame hash; a run that does not finish, or a refused document, fails the command
- two runs of one tree at one checkout path print the same figures; the path itself moves flash by tens of bytes, so figures are compared within CI or within one lab
- CI's esp32c3-4mb and esp32s3-4mb panel legs measure in full on every push to main and scheduled run, and on a pull request that touches `lumilang/minimal/` or carries `run-perf-gates`; another pull request that changes what the image reads (the engine pin, LVGL's patches and settings included) links each leg's chip at the shipped optimisation only (`measure --link-only`, no QEMU run), so `minimal_flash` is measured for esp32c3 and esp32s3
- the size report shows the totals measured main to head on a pull request, `minimal_flash` per chip first in its summary table beside the shipped images' LumiLang + LVGL code, publishes all three on main, and gates none (`tools/sizereport.py`)
- `measure` also links the Home Assistant cards build (arm `ha`): the minimal image with the parts that every `lumilang/examples/ha_widgets*` variant needs to draw, still and after a tap and a drag, as the full engine draws it [host], named once in `lumilangmin.HOME_ASSISTANT_CARDS`; it is recorded as `minimal_flash_ha` per chip, linked by every leg that links `minimal_flash` and shown in the size report beside it
- `python3 tools/lumilangmin.py parts` prints what each part costs: the minimal image with that part alone kept, less the minimal image

## note

The first figures are in the pull request that adds the tool.
