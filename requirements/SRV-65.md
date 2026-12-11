# SRV-65 — The owner is asked the question that best splits the shortlist before the first drive step, and an answer reorders the candidates and never removes one except e-paper

## need

The probe cannot see the screen size, shape or technology, and a person knows them at a glance. Asking costs the owner time, so the service asks only what separates the boards it is still weighing, one question at a time, and a wrong or missing answer must never hide the true board.

## accepts

- the question is chosen over the weighted shortlist by expected information gain, highest first and recomputed after each answer; one is asked only at 0.1 bit or more, at most four a session with touch counted, never twice, never what the probe measured and nothing when all candidates share the value or none declares it (`packages/board-fingerprint/test/ask.test.js`, `vectors/questions.json`)
- the size question offers the printed sizes the candidates' recorded diagonals snap to within 3 % (3.5, 7, never 6.94), plus other and I do not know; shape, technology and resolution are asked only when the candidates differ (`vectors/questions.json`)
- a size answer scores each board by a log-distance kernel of the answer against its recorded diagonal as it is: 7 against 6.94 is 0.9996, against 5 0.51, against 4.3 0.24, against 3.5 and 2.4 the floor 0.1, never zero (`vectors/size_score.json`, the kernel table in `test/ask.test.js`)
- answers weigh candidates and drive order, the top three offered first; none excludes a board except an e-paper answer against a declared other technology, recorded with its time as hard-by-owner and reported, never silently overridden, when the probe measures the opposite (`vectors/ask_effects.json`)
- a wrong size answer still reaches the true board, I do not know and other change nothing, and an answered size changes no dpi, setup-line or key field (`test/ask.test.js`, lumilang-fleet-api `test/ask-step.test.ts`)
- the service puts the `ask` step (options are page-owned ids and printed sizes, never text) after the free measurements and before the first drive step and before the photo; the ledger row lists demoted and removed boards and the trace `choice` row holds the question, options, gain and boards left (`test/ask-step.test.ts`, `contract/boards.md`)
- the JavaScript and Python implementations give identical results on every vector (`test/vectors.test.js`, `python/test_board_fingerprint.py`)

## note

Built and host-tested in lumilang-tools (board-fingerprint 0.6.0) and lumilang-fleet-api; no owner has answered on a real board. Unmeasured choices: the kernel width 0.29, the floor 0.1, drive cap 3, prior half-life 3. The probe sends no width, height or panel class yet, so nothing is skipped as measured, and the conflict card for an e-paper answer against a measured panel is not wired. Decided 2026-10-16 (DEC-160, DEC-162: size is graded by distance and never a filter; no data-quality weighting in the ranker).
