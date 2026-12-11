# SRV-95 — Whether some firmware here drives a board's display and touch is stated apart from whether the probe can draw on it, and a board no firmware drives names its blocker and an issue

## need

One flag answered two questions. `drivable: false` meant that the detection probe cannot draw on the bus, true of
every P4 board, and it was read as "no firmware can drive this board", which is false: the panel image drives MIPI-DSI,
QSPI and RGB panels the probe has no code for. The ranker states the two apart: `probe_draws` for the probe,
`drivable` for whether any firmware in this repository drives the board's display on the scanned chip. A board that
stays not drivable says why, in one place, with the issue that removes the blocker.

## accepts

- a ranked row carries `drivable: false` exactly when `firmwareDrives(bus, scanned chip, controller)` is false and `probe_draws: false` exactly when `probeDraws(bus, scanned chip)` is false, and neither key when true; the JavaScript and the Python twin give the same rows (`vectors/rank.json`)
- neither key changes a ranking: the hash of every ranking (`scripts/eval/dumprank.ts` in lumilang-fleet-api) is the same with the keys and without
- `firmwareDrives` is true for a DSI controller on a P4, a QSPI AMOLED controller on an S3 and an ST7701 RGB panel, and false for a chip with no panel image, a controller with no driver of its own, a name listing controllers of two families, an ILI9488 on SPI and a bus the chip lacks (`test/rank.test.js`)
- `firmwareDrives` reads `firmware-drives.json`, generated from the hardware-support manifest (HW-150) by `tools/hwsupport.py drives` for every (bus, controller) of the corpus, with CI's panel matrix as its built chips; no table of it is kept by hand, and `drives` agrees with the boards' verdicts (`tools/test_hwsupport.py`)
- the fleet API's `untested` step follows `probe_draws`, not `drivable`, and its candidates carry both keys when false (`test/candidates-p4.test.ts`)
- every board of boards/board-data.json has a verdict with its evidence (file and line, build target, commit), and each one no firmware drives names a blocker, a remediation and an open issue (the audit table, `reports/boards/drivable-audit/`, derived from the manifest's verdicts once HW-151 exists)

## note

The verdict is chip, bus and controller; a missing pin, size or timing is a data gap listed beside it (`setup_line_gap`), not a
reason for the flag. Touch is stated separately in the audit (driven, no driver, none stated). Nothing here ran on glass:
every verdict is code and build evidence. The ranker's gates on the probe's reach are SRV-96.
