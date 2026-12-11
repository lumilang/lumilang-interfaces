# CLD-81 — One allow-list file names every field a record, scan or session event may carry, and four tests keep it

## need

A field added on one side and unknown on the other either breaks the match or leaks; one list, read by every test, stops both.

## accepts

- `allow.json` in the board-fingerprint package lists every key path with a class, and is the only source
- a firmware host test, a package test in both implementations, a canary test and a service test fail on a key of the structured record, scan or event that the list does not allow (raw log lines are not keyed; a credential rule drops them)
- the canary seeds a Wi-Fi name, a password and a token into the firmware and finds none in any captured output or parsed record
