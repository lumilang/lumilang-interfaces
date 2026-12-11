# OTA-9 — Stable reaches panels in waves by a deterministic bucket, and a halt stops it within one check

## need

A panel that shipped without understanding waves and halts can never be
held back, so the panel side precedes the first release; advancing the
waves automatically is OTA-10.

## accepts

- a panel installs a manifest's image only when `halted` is false, its board is in `boards` (or `boards` is absent), and its bucket, the first two bytes of SHA-256("<salt>:<panel id>") mod 100, is below `rollout.pct` (host-tested against vectors tools/mkstore.py also passes)
- a manifest set to halted is honoured by every panel within one check interval after the store serves it, and an install already written stays on probation as before
- an install asked for explicitly bypasses the wave but never a halt
- a halt reaches a sleeping panel at its next update check, at most an hour plus one sleep interval after the store serves it, and the document says so
