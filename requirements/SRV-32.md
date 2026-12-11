# SRV-32 — Identify sessions the library could not name, that a person corrected or that failed wait in an open queue, and a maintainer's decision ends in a board's id, name and setup line

## need

The matcher learns only from what it got wrong or could not name. Those sessions must reach a person who decides them. That decision must be what a client actually sends to the board. One firmware image serves every board of a chip class, so the answer is a setup line, never a build.

## accepts

- the maintainers' listener lists, oldest first, every undecided session whose matcher decision was not `match`, whose outcome picked or imported another board than the best, or whose setup failed, with its reasons, candidates, the person's outcome and proof, and its age; the public listener answers 404
- a decision is `assign`, `new-board` or `reject`; `assign` and `new-board` store the board id, its name and its setup line (panel_setup.c fields with `id=` and `bus=`, never `mac=`), `reject` stores none
- an `assign` becomes an approved pending confirmation that reaches the library only through `promote()`, never by rewriting the library
- one decision per session, logged without naming a person, and kept with the session (SRV-43)

## note

Contract: lumilang-fleet-api `contract/setups.md` (`/v1/queue`, `/maintain/queue`).
