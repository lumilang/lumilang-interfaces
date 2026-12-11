# SEC-29 — Every surface that takes untrusted input is analysed, mitigated or accepted, and enforced, in a public document

## need

A weakness found in the firmware, the renderer or the interpreter is only reduced when someone can see its
status, its mitigation and the check that fails if the mitigation goes. A finding kept in a private report
is forgotten, rediscovered by anyone with a model, and never enforced. The surfaces are written down in
public, as analysis and mitigation, and a new capability that takes untrusted input is written down before
it lands.

## accepts

- docs/security/README.md holds one row per surface with id, area, finding, severity, status, mitigation, enforcement, tracking and reproducer, and an area file holds its analysis (`python3 tools/surfacecheck.py check`, a CI step)
- the check refuses an empty cell, a mitigated row that names no pull request or decision, or no enforcement file that exists, an open row without a tracking issue or an open register entry, an accepted row without a decision, a reproducer folder no row names (`python3 tools/surfacecheck.py selftest`, one broken tree for each)
- a mitigated finding's reproducers are cases `panel/test/test_surface_reproducers.py` runs under ASan and UBSan, and each aborted on the audited commit
- nothing under docs/security holds a token, key, address, e-mail or personal name (the same check)
- a capability that takes untrusted input has its row and heading in docs/security before it merges (`CLAUDE.md`)

## note

Decided 2026-12-03: surfaces are public documentation, not secrets. The register has no field that links a
requirement to a surface: a requirement for such a capability names its SURF id in its note. The regular
expression requirements of display-fleet#5128 do so when that pull request merges (SURF-63).
