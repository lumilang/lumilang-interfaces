# SEC-1 — TLS, per-device credentials, and secrets at rest

## need

TLS-only transport, per-device credentials, topic isolation, credential
storage at rest. A broker with per-device ACLs and proven isolation is
already deployed; nothing further belongs in a proof of concept.

## accepts

- no device can observe or influence another device's traffic
- credentials at rest survive physical possession of a device

## note

Scoped exception, 2026-09-27: if the user has no https, they
know the risks, so a warning says HTTPS is recommended if Home
Assistant allows it. A camera frame a panel fetches from Home
Assistant (PLG-95) is plain http only when Home Assistant serves no
https, never a downgrade when it does, and lumilang-ha raises a
repair issue recommending HTTPS. Nothing else here changes.

2026-10-04: key protection comes in tiers (research/cloud-onboarding-concept-2026-10-04.md, section 9): the default DIY board resists a stolen server and a stolen certificate (blast radius one device, owner revocation, SEC-12), not physical possession. The second accept stays unmet and is named so; DEV-26 is the tier that narrows it.
