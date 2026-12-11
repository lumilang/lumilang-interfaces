# SRV-33 — The fleet API keeps a panel's kept or reverted screen configuration with its fingerprint, nothing personal, only to improve board configurations and detection

## need

A report of a configuration that worked or failed on real glass is the
evidence the board library and detection need (HW-72). It is about the
board, never about the person, and is kept without expiry (SRV-43).

## accepts

- `POST /v1/screen-reports` takes `{schema:"screen/1", id, config, result:{ok, input, reason?, reached?, unreached?, seconds?, misses?, evidence?}, source, firmware?, panel?, session?, origin?, dropped?, record?, client:{kind:"panel"|"page", version?}}`; unknown keys are refused (400) and a body over 16 KB too (413); 201 answers `{experimental, id, trust:"pending"}`; it is stored as a setup attempt with its test (SRV-35) and enters quarantine (SRV-37)
- `config` is a setup line of the panel's fields only: a `mac`, `ssid`, `pass` or any key not on the field list is refused (422) and nothing is stored; `record` is stored as the package's `knownRecord`, which holds no MAC
- the report id makes delivery idempotent: a repeat answers 200 with the same id and stores nothing new
- a report without `panel` (a first test that failed before the panel drew its id) is kept unlinked; a decision without a session or panel is refused (422)
- the attempt tables hold no client address, MAC, Wi-Fi, account or HA id; the panel's and the setup attempt's random ids are pseudonymous and documented; no column references an account, store or auth table, and no request is logged
- 30 reports an hour per client address, counted by the platform limiter's hash; over it, 429 with Retry-After
- no sweep deletes a report (SRV-43); the contract states the purpose (improving board configurations and detection) and that no export, sale, third party, advertising or training uses them
- tests: a report stored and repeated, a refused `mac=`, a body carrying a MAC, an SSID and a password leaving none in any table, the limit, and every report found with the clock moved 10 years on

## note

The setup-session model (one session per attempt linking fingerprint, tried configurations, tests and decisions) is being
designed in research/setup-sessions-2026-10/DESIGN.md; `screen/1` maps onto its attempt. Fake-data detection reads the
features computed from `evidence` server-side (SRV-37); no verdict is built here.
