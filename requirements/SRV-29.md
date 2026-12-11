# SRV-29 — A setup kept on the glass is a soft confirmation, and a fingerprint reaches the library only from several scored confirmations or a maintainer's approval

## need

A person finishing a setup wants proof that it worked, and the library needs
to know which setups really ended with a working screen. The glass's own
check is good evidence, but one person can repeat it, so a single one is a
vote, not a verdict.

## accepts

- the proof URL carries a 128-bit token, stored hashed, read-only, no cookie, expiring after 30 days (410) and deleted with the key's link; a scan stores only its time and the check's answers
- each confirmation is scored by the package's rule: a setup kept on the glass (a kept attempt from HW-73's check, whose `{"t":"confirm"}` lines the flash tool received) 1.0, a QR scan passing the plausibility check 1.0, typed digits 0.5, skipped 0.25, a failure with the same fingerprint and board −1.0
- a fingerprint → board configuration cluster is exported for the library only at a score of at least 3.0 from at least 3 sessions on at least 2 days with a glass or QR confirmation, or with one such confirmation plus a maintainer's approval; a test shows a single confirmation is never exported
- a cluster far from the board's existing samples needs a maintainer's approval whatever its score; at most 20 promotions per board per library build
- confirmations are kept without expiry and, once their key is deleted, linked to no key (SRV-43)

## note

Scoring and promotion are probe/FINGERPRINT.md §5.5; the package's promote() is the one implementation.
Amended 2026-11-14: the panel draws no QR code any more (HW-39), so a setup kept on the glass counts where a scan
did. Not built yet: the package's promote() and the service still count only QR scans.
