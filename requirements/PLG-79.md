# PLG-79 — The store publishes a bounded list of Python apps a panel can install, with each app's url, bytes and sha256

## need

A panel that installs a Python app by itself needs somewhere to have heard of it. `device.json` carries sets only and is capped at what a panel holds (`CAT_MAX`, 2048 bytes), and `catalogue.json` is written for a person. The panel fetches the app over HTTPS on a tap (DEC-163, 2026-10-16), so the store publishes an `apps.json` beside `device.json`: per app a url, byte count and sha256. A panel reads it as it arrives, so its size is not bounded by a panel's buffer. Native modules stay pushed.

## accepts

- the store publishes `apps.json` beside `device.json` (additive: `device.json` is unchanged) with one entry per `kind: python` app listed in `plugin/store/store.json`, each naming id, kind, version, requires, url, bytes, sha256 and targets
- each entry's url resolves inside the store origin to a file of exactly those bytes whose sha256 matches; `verify()` reads the file back and refuses a missing file, a size or hash mismatch, and a url that leaves the origin
- every `apps.json` entry begins with its `id` member, where a panel reading the list as it arrives starts a row, and `verify()` refuses an entry that does not; the file has no byte or entry bound, because a panel keeps only the rows it can run (PLG-107)
- the sha256 gives integrity against the bytes fetched, not authenticity of the publisher
- the store page says "Install from the panel's plugin-manager" for each pushed app and has no install button

## note

Python apps only. The panel side is PLG-107: the plugin manager reads this list.
