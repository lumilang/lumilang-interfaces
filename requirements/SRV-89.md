# SRV-89 — A board on a chip the probe cannot draw on is offered with its setup line on its I2C answers, marked probe_draws false, while the probe still refuses to draw or test it

## need

A board on an ESP32-P4, such as the M5Stack Tab5, can never be offered today: the ranker treats every bus on a P4 as unreachable, so a scan that names the chip, the memory and a board's I2C parts still ends with no board. The setup line of such a board is known, so it should be offered when the chip and the I2C answers match its file, and marked as a board the probe cannot draw on. Drawing on it and testing it stay refused, since the probe has no driver for the bus. Whether some other firmware drives the board is a different question (SRV-95): the panel image drives the Tab5, which the probe cannot.

## accepts

- a scan of an ESP32-P4 with 16 MB flash, 32 MB PSRAM and three or more of the parts the Tab5 file declares answering on its pair 31/32, from a probe that reports `draws: []`, ranks `m5stack-tab5` first, and its offer carries `probe_draws: false` and no `drivable` key
- a board on a P4 is offered only when its file agrees with the scan on chip and on I2C; with no matching I2C answer none is offered and the best map out of reach is named as before
- an offer on a bus the probe draws on carries no `probe_draws` key, and every ranking on another chip is the same as before (vectors differ in no row for another chip)
- `probeDraws` (rank.js, formerly `busDrivable`) follows the chip's peripherals: a P4 draws spi, i80, rgb and dsi, a probe's own `draws` list overrides it, and `offerable` still adds qspi on a P4 (rank.test.js)
- no P4 board without a setup line is offered (the candidates route holds it; the evaluation run lists the offered P4 ids against the catalogue)
- the probe's `pl_bus_probe_draws` and the ranker's `probeDraws` give the same answer for every chip and bus the probe draws, and a test ties them (test_logic.c, rank.test.js)
- a setup line's own `sdio` pins are the coprocessor's declared lines: `parseLine` against a record that marks them reserved (a P4 record reserving 14-19, the Tab5 line `sdio=12,13,11,10,9,8,15`) refuses none of them, while the same GPIO in any other field of the line is still `pin_reserved` (`vectors/setup_line.json`, both languages)
- the candidates route, given a P4 record that reserves GPIO 15, still ranks `m5stack-tab5` first with `probe_draws: false`, and its step is `untested`, not `lamp` (lumilang-fleet-api `test/candidates-p4.test.ts`)
- the fleet API's candidates route keeps `probe_draws: false` on the offered candidate and none on a bus the probe draws on (lumilang-fleet-api `test/candidates-p4.test.ts`, a synthetic Tab5 scan ranks `m5stack-tab5` first through the route)

## note

Slice R1 and R1b of the one-source board data plan. The ranker is `lumilang-tools/packages/board-fingerprint/rank.js` with its Python twin; the probe's copy is `probe/main/logic.c`. The setup line is served by the fleet API, not by this rule. A P4 map is a board file or reference entry of the bundle, built by the generator (HW-146), so the committed corpus offers the Tab5 with no scratch data. A line's `sdio` pins are exempt from the reserved-pin check because the probe's P4 reservation (14-19, the EV board's default SDIO lines) covers the Tab5's C6 reset; a pin an `sdio` list shares with another field is still refused through that field.
