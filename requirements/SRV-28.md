# SRV-28 — Identifying a board through the fleet API records the identify session as a setup record kept without expiry, never linked to an account

## need

Identifying a board is a service: the person sends their board's
measurements and gets an answer. The answer gets better only if the service
keeps what it learned, so using it records the session. That record must
stay about the board and never about the person or their account, and what
identifies a person can be taken out of it (SRV-43).

## accepts

- `POST /v1/identify` answers the package's decision, candidates, next step and question, and starts the identify session as one setup record; there is no route that identifies without recording, and choosing a board from the list calls nothing
- the routes live in lumilang-fleet-api and its Postgres, in their own `setups` schema made by its migrations; no column there references an account, store or auth table and no query joins them (a test reads the foreign keys and the source)
- every body is checked by the package's strict validator before anything is stored; bodies over 16 KB are refused; rate limits use the platform's limiter, counted per HA instance for relays
- answers, the outcome and the contribution are added with the session's bearer key; stored records hold no IP and no HA instance id
- stored records may hold `client_id`, `fwk` and `build`, which the package's parser reads, so they are never noted as unread; they hold no MAC: a MAC-shaped value in a record, a probe line, a probe log or an event is replaced on ingest
- a test that sends a MAC-shaped value in each finds none in the session, its trace, its probe log or the service's log
- a unique `client_id` makes delivery idempotent: a repeat with its client-made `session_key` returns the same session (200), and another key for that `client_id` is 409
- stored records hold the record v2 without loss (every field the package knows, the decay sweep's settings and per-pin values included); a record of another version, or whose decay section is incomplete or inconsistent, is refused with 422
- they hold the detection, the answers, the confirmed board configuration, success or failure, versions and timings, and none of the forbidden fields of probe/FINGERPRINT.md §5.3; client addresses are not stored or logged on these routes
- each record is in one state, detected, imported, user_picked, confirmed or failed; a setup that reached a working screen is a soft confirmation, scored by its proof (SRV-29), and never trusted alone
- a board configuration imported on the page is sent with its source format, the importer version and the mapped configuration, never the imported text; secret-like keys are dropped by the package's builder
- maker and model arrive with the optional contribution (SRV-30); stored normalised, the raw text only when non-empty and capped, never rendered as HTML or a link
- records are kept without expiry (SRV-43); `DELETE` with the key removes only photos, free text and the key's link, tested with a moved clock
- paths contain none of the words generic blocklists match, CORS allows any origin without credentials, and responses and the contract say the identification is experimental
- the detection is the vendored package's, held to the same vectors

## note

Home: lumilang-fleet-api. Retention decided 2026-10-15: kept without expiry (SRV-43, DEC-135).

The contract: probe/FINGERPRINT.md. Experimental: detection needs data to work.
