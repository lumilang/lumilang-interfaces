# SRV-97 — A stored session says whether its record came from a board, QEMU, the host or a simulation, as the run declared it, and unknown when nothing says

## need

Runs of the probe's host build, of QEMU, of a replayed console and of the simulations reach the fleet API exactly as a real board's do and look like one: most stored records are not from a board, and an origin the service guessed from a build string and pins was often wrong. Each session has to carry what its record came from, declared by the run that sent it and never assumed to be a board, so real data can be told from the rest now and later.

## accepts

- a session has a record origin of board, qemu, host, simulation or unknown, set when the service stores or attaches a record, from the origin the sender declares (`record_origin` beside the record) and from nothing else (`test/record-origin.test.ts`)
- no declaration is unknown: a board is never concluded from a missing marker, a build string or a pin reading
- a marker in the record outranks a declaration: firmware `host` or the host build's hello build is host, the replay build is simulation, and a probe none of whose pins reads high under pull-up is qemu, however the sender declared it
- the page declares board when the probe's hello build is a hash of 9 to 16 hex digits, as every real board prints it, and declares nothing otherwise (`tools/test_page_fp.js`)
- a session opened by a test run (`test_for`) is simulation; a value outside the five is refused with a 400
- a declaration is the sender's claim, not proof: a client can declare board for anything, and the field is no authentication
- the maintainers' timeline of a session names its origin
- a backfill sets the origin of sessions stored before the field from a classification, prints its count per origin by dry run, writes only with `--apply` and only sessions still unknown, and puts back exactly the sessions it set

## note

Evidence: 2026-10-19, development database, read-only: 769 sessions, 21 labelled device, 102 emulator and 438 host by the earlier guess, 93 with a record and no origin. The session `origin` column (identify, setup, picked, test) is how a session was opened, so this field keeps its own name. The values were device and emulator before the owner confirmed board and qemu on 2026-10-19; a replayed console is simulation, it has no board behind it. The probe, the page and the harnesses declare in display-fleet; until they do, a session is unknown.
