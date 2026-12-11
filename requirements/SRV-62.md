# SRV-62 — The chooser asks whether the board has a touch screen whenever touch is not yet established, early by information gain when no touch part answered on I2C

## need

The touch question was picked only by information gain over two or more candidates, so a session with one candidate was never asked and the board's touch was never looked for. Whether the board has touch decides whether a touch test is owed, and a board without it can be confirmed only on the owner's no, so the question does not depend on what the catalogue holds for the chip.

## accepts

- a page announcing step_ask is sent the ask.touch step (yes, no; the page adds do not know) before the confirm step whenever neither a declared touch part nor a passed touch test nor an earlier answer settles it, whatever the catalogue holds for the chip
- while no touch part answered on I2C, ask.touch competes by gain from the first ask on, with dont_know, and keeps a place under the cap of four (lumilang-fleet-api `test/ask-step.test.ts` "the touch question while no touch part answered on I2C")
- a touch answer reorders the candidates and removes none (DEC-160; same test)
- a lone I2C answer at 0x38 or any other address is never touch evidence for this rule
- the answer yes with no touch part declared makes the next steps look for the part with a `touch spi cs=...` step on the display's SPI pins, the chip-select candidates being those the catalogue's touch lines of the chip use (a part that does not answer is a result the owner decides on, never a pass)
- host tests cover the one-candidate case, a settled touch, an earlier answer and the SPI step

## note

Decided 2026-10-16; the early ask by gain DEC-173, host-tested only, its gain reaches 0.1 bit only where the library states a board without touch. A driver the probe does not have needs an issue and a discussion first.
