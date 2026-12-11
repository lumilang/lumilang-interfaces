# PROV-2 — An unclaimed panel on Wi-Fi is findable on the LAN and says nothing secret

## need

Home Assistant should show a new panel on the same network without the person typing an address, yet an unclaimed panel is the least trusted device on the LAN, so what it announces is public and only while it can be claimed.

## accepts

- the mDNS service `_displayfleet._tcp` carries exactly the fields `v`, `id`, `m`, `w`, `h`, `cap`, `fw`, `st`, `t`, `fp` and `mac`, and no pop, nonce, name or Wi-Fi setting (host test of the TXT builder)
- it is advertised only while the claim window is open, and a provisioned panel is silent on mDNS (host test)
- Home Assistant's zeroconf matcher starts a flow for the fixture advertisement and ignores one without `v=1`; a panel Home Assistant already knows by MQTT aborts the flow (plugin test)
- a panel with no network time is still locally claimable and advertises `t=0` (host test)

## note

Concept section 17 (the owner decided on 2026-10-04 that displays announce themselves and are claimed in the HA plugin, next to Improv). Not expressible in QEMU: its user-mode network shows no mDNS, so discovery is checked on glass. Improv Serial may be an optional way to Wi-Fi; this starts once Wi-Fi is up. The experiment that states flash and heap on esp32c3 and esp32s3 comes before firmware.
