# SEC-29 — Every surface that takes untrusted input is analysed, mitigated or accepted, and enforced, recorded in private first

## need

A weakness found in the firmware, the renderer or the interpreter is only reduced when someone can see its
status, its mitigation and the check that fails if the mitigation goes. A finding nobody tracks is forgotten
and never enforced; a finding published before it is fixed hands it to anyone who reads it. The surfaces are
written down in the private register first, as analysis and mitigation, and a new capability that takes
untrusted input is written down there before it lands.

## accepts

- private-requirements' security/README.md holds one row per surface with id, area, finding, severity, status, mitigation, enforcement, tracking and reproducer, and an area file holds its analysis (private-requirements' `tools/surfacecheck.py check`, a step of its CI)
- the check refuses an empty cell, a mitigated row that names no pull request or decision, or no enforcement file that exists, an open row without a tracking issue or an open register entry, an accepted row without a decision, a reproducer folder no row names (`python3 tools/surfacecheck.py selftest`, one broken tree for each)
- a mitigated finding's reproducers are cases the firmware's `panel/test/test_surface_reproducers.py` runs under ASan and UBSan, in private-requirements' CI against a pinned lumilang-firmware commit, and each aborted on the audited commit
- nothing under security/ holds a token, key, address, e-mail or personal name (the same check)
- a capability that takes untrusted input has its row and heading in the private record before it merges (`CLAUDE.md`)
- no public repository, pull request, commit message or CI log carries a finding's text; a finding is published only by the owner's decision

## note

Decided 2026-12-27 by the owner: security issues are recorded in private first. This replaces the decision of
2026-12-03 that surfaces are public documentation. The register has no field that links a requirement to a
surface: a requirement for such a capability names its SURF id in its note.
