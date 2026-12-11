# FMT-30 — LumiLang's maths is integer or fixed point; a float, double or int64 helper it calls is a measured, listed exception

## need

An esp32c3 has no FPU and no 64-bit ALU, and an esp32s3 or esp32p4 has no double. A 64-bit multiply, divide or
shift, any double and, on a c3, any float compiles to a libgcc helper call of tens to hundreds of instructions. One
such call per value read on every frame costs more than drawing the value. The goal is 30 fps: one frame is 2.5 M
instructions on a 160 MHz c3, counted conservatively. So LumiLang computes in integers or fixed point. A helper
call is allowed only where its cost has been measured and the call is listed. The list only shrinks, so a
helper that spreads unseen shows up as a failure.

## accepts

- lumilang.c calls no int64 helper (`__*di3`) and no double or float libgcc helper that `tools/math-helpers.json` does not stage or this entry does not list; LumiLang's other objects call no int64 helper beyond its `int64_objects`; `tools/mathhelpers.py check` fails on a new call, an owned part's call and a stale entry, on every image CI builds (CI `panel`)
- `mathhelpers.py int64` runs the int64 rules as a step of their own
- the value language's parts (`lumilang_value.inc`, `lumilang_value_number.inc`, `lumilang_value_use.inc`, `lumilang_text_value.inc`) call no int64 or double helper; single-precision float is their one exception, below
- the staged entries are today's uses per image and function, dated, pointing at their rows in #3964. A change that removes a use removes its entry; a new use is measured and listed as an exception, or written in integers. Only DEC-286 adds one: a staged object function's helper moved to its record successor (`moved`)
- each worked example in the note has its integer form and the form to avoid, with what a call costs
- a cold path (at most about once a second or per user action: sensor sampling, configuration, setup, network handlers)
  may compute in single-precision float with no instruction counts: its function carries one line naming the path and
  its rate (`cold ... @req FMT-30`), and `tools/math-helpers.json` lists it under `cold` with the rate's evidence
- `mathhelpers.py` refuses a cold entry without that line, one a direct call from a `hot` function reaches and a double
  or int64 helper on a cold entry alone; it follows no call through a function pointer or from another object
  (`selftest` runs the cold example below)
- a double helper needs its measured cost and a line in the exceptions table, cold path or not
- a 64-bit product of two 32-bit words is inline on every target with no 64-bit type: the ISA's high multiply
  where it has one, four 16-bit products elsewhere; `panel/test/test_lumilang_drag.c` holds each form exact
  against a 64-bit reference

## note

**Worked examples.** c3 instructions a call: the ROM helper stepped under QEMU esp32c3 (gdb `stepi`), median (min to
max) of 15 operand pairs, 2026-11-07. The c3 and s3 helpers are in ROM (`esp32c3.rom.libgcc.ld`,
`esp32s3.rom.libgcc.ld`) and cost no flash; an esp32p4 has a float FPU.

| helper | c3 instructions | s3 |
|---|---|---|
| `__addsf3` | 69 (57 to 96) | FPU, 1 |
| `__subsf3` | 74 (67 to 101) | FPU, 1 |
| `__mulsf3` | 108 (104 to 109) | FPU, 1 |
| `__divsf3` | 106 (102 to 110) | ROM call |
| `__ltsf2` / `__eqsf2` | 20 / 17 | FPU, 1 |
| `__fixsfsi` / `__floatsisf` | 20 / 52 | FPU, 1 |

| case | write | avoid |
|---|---|---|
| a millimetre in pixels | `lumim_millimetres_px(milli, dpi)`: one multiply and a divide by a constant | `mm * dpi / 25.4` in double: four helpers |
| a percent of a box | `fixed_percent_pixels(hundredths, length)`: one multiply, one divide | `length * percent / 100.0` |
| a decimal from a document | `lumilang_decimal_span()`: digits into an int32 and a scale | `strtod()` |
| a step count from the clock | `floor(g.uptime / 150)` on an exact float (below 2^24) | a double clock |
| a value's number | the value language's float32, one helper an operator on a c3 | a double, two to three times the cost |

**Exceptions.**

| call site | why no integer form | c3 instructions a call | frame | date, commit |
|---|---|---|---|---|
| `value_evaluate` and the kernels of `lumilang_value_number.inc` (the value language) | a document's numbers span 1e-4 to 1e9 and need relative accuracy; Q16.16 held a value at 32768 and lost precision under 1/65536 | 17 to 108 a float operator, plus the dispatch | over the 133 examples, of the 17 that evaluate per frame: median 61 operations a frame (3,436 instructions, 0.14 %), p90 326 (17,492, 0.70 %), the heaviest voxel_house 1,797 (141,993, 5.7 %, 0.057 frames) | 2026-11-07, PR #3963 |
| `number_to_double`, `number_of_double` (`lumilang_value_number.inc`): a value's number to the double an ease, a drag's readout, a group binding, a set, a shape or a scene still computes in, and back | the parts across the bridge compute in double (#3964 stages each) | none: built from the float's bits, no helper on any image | none a helper | 2026-11-07, PR #3963; removed with the last staged double they serve |
| the group binding's `double group` (`ctx_lookup_in`, `group_bind_lookup`) | the shapes group keeps its named values in double (#3964) | none: crosses through `number_of_double` | none a helper | 2026-11-07, PR #3963 |

**Hot and cold.** A hot path runs per frame, per patch or update, per touch event or per value read. The cold
example, run by `python3 tools/mathhelpers.py selftest`:

    /* cold: the light sensor's 1 s sample timer @req FMT-30 */
    static float lux_of(int raw) { return raw * 0.0576f; }
    "cold": {"lux_of": {"rate": "once a second: the sensor timer, period 1000 ms, its one caller", "date": "..."}}

The first real entry is the VEML7700 driver's lux conversion (#3969), sampled once a second.

2026-11-07 (#3963): the value language computes in single-precision float, its one exception, because Q16.16 held a
value at 32768 and lost precision under 1/65536. Reopened if an integer form reaches the same range and precision for
less.
