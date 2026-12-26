# OTA-7 — An image reaches a panel only through the release channel it follows, and promotion moves the same signed bytes

## need

Every build of main is published to the development address, by design, for
development devices. What a customer's panel follows is served from the production
address and never from the development one, so the hardware gate (OTA-8) and the
waves (OTA-9) stand between a merge and a customer's wall.
Design: docs/infrastructure/ota-channels.md.

## accepts

- a build of main publishes only to the development address; alpha, beta and stable are served from the production store address and change only through a merged edit of release/channels.yml
- every channel manifest names its image by SHA-256 under images/, and a promotion that names a digest CI did not publish, skips a channel, or differs from the digest of the channel below is refused by CI
- the panel follows the channel named in NVS, chosen in Settings or by `FOLLOW STABLE` on a control transport and never by a remote word for dev (OTA-18), defaults to stable in a customer build and to dev in a dev build, and up/announce carries it as `ch`
- changing channel never installs an image older than the running one or numbered below the highest build the panel confirmed; the panel keeps its image until the new channel passes it (`panel/test/test_store_url.c`)
- a customer image carries the release signature only, so a dev key can never update a customer board
- every manifest CI publishes for signed images, the development address's and each channel's, ends in the release key's signature, and a publish that cannot sign it is refused
- no URL compiled into a customer build is on the development address, except the one fixed development manifest of the channel option (OTA-18)

## note

Planned: no alpha, beta or stable channel exists yet. The releases lumilang.ai offers have a route of their own until then, kept in the website's register.

2026-11-18: development images may be reached by a panel whose user switches the channel in Settings (DEC-303), so a customer image may carry the option and with it the one fixed development manifest address; no other development address, and no address taken from a console, a sheet or a document. A flavour without the option has neither. `FOLLOW dev` is not accepted: TAP, DOWN, MOVE, UP and SWIPE share the control parser, so until signed control (SEC-8) a remote confirm could be forged.

2026-12-24: OTA-24 adds a route, not a channel: a panel's server re-serves a channel's signed manifest and images byte
for byte, so the same signed bytes reach the panel and the panel's key and floor still decide. A panel its server manages
follows that server instead of its channel's address.
