# DEV-38 — A panel announces its power state and battery on retained topics, and Home Assistant says what its screen is on one

## need

Home Assistant cannot tell a sleeping panel from a dead one, nor wait for it. It must read the panel's mode, interval, last battery and the wake it was woken by, and must publish the content it wants shown in a form a panel that wakes later can check against what the glass shows.

## accepts

- the topic `up/power` is retained JSON with `v`, `mode`, `interval_s`, `seq`, `wake` (timer, key or first), `cfg_rev`, `rev_seen` (the `r` of the last `dn/lumilang/rev` it applied), `seen` (`doc` and `state`, the 16 hex digits it applied) once it applied one, `t_ms` and, when sampled, `batt` with `mv`, `pct` and `chg` only where known (host test)
- on a board with a power monitor `batt` also carries `ma`, the signed current in milliamps (PWR-8; host test)
- `up/power` also carries, when known, `boot_ms`, `draws` (at most four of `h` hash, `k` full, partial or skipped, `at`, `ms`, and `draws_more`), `lease` (the leases held past 60 s) and, in `t_ms`, `radio`, `assoc` and `ack`, which split `wifi` into radio start, association, the DHCP acknowledgement and the bound address (host test; the values only on a board)
- the topic `up/status` takes a third value `sleeping`, retained, published before a clean disconnect that suppresses the last will; a crash while awake still fires `offline` (host test)
- the topic `dn/lumilang/rev` is retained `{"r","doc","state"}`, each a 16-digit lowercase hex FNV-1a 64 of the exact retained payload bytes, published after the document and state, and a panel with equal hashes skips both (host test)
- the payload never carries a credential, and the log lines about it never name one (host test)
- `up/power` also carries `wake_src`, the name of the declared source that woke the panel, and `wake_allowed`, the names of the sources armed, both when known (PWR-9; host test)

## note

2026-10-19: `up/power` gains the wake stamps of PWR-7; the strings are additive, `control` stays 1.14 because the core's goodbye passes the text through unread.

2026-10-16: slice 2 of the concept covers the panel's side; Home Assistant publishes `rev` (HA-88).

2026-10-17: Home Assistant (display-fleet-ha#283, #284) publishes `rev` so and marks a sleeper online until its last message plus 1.5 times `interval_s` plus 60 s. The panel matches from the revision-hash slice on: lumilang-remote hashes each retained document and state with FNV-1a 64 as the pieces arrive, the record keeps the two hashes, and `seen` reports them.
