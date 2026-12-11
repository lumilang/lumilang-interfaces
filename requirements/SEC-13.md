# SEC-13 — A panel renews its own credential, and one that was off for months returns without a visit

## need

Certificates expire, and panels spend months in drawers. Renewal must need no person, no identity provider and no broker, or an outage of any of them takes displays dark.

## accepts

- with 2-minute test certificates a QEMU panel stays connected across three expiries
- an expired certificate within the grace period renews by a signed HTTPS call (API test); beyond it the claim screen appears (host test)
- renewal never calls the identity provider (counting test)
- key rotation keeps the device id (API test)

## note

Numbers, concept T6: leaf 90 days, grace 365 days. Decided 2026-10-04: the panel renews 15 days after issue; this replaces the concept's 45 days of uptime. A panel has SNTP but no RTC, so the server also sends `renew_after_s`.
