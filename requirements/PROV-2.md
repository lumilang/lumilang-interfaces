# PROV-2 — A panel with no server finds the servers on its LAN, and only servers announce themselves

## need

A new or reset panel on Wi-Fi should find its server without anyone typing an address. The server is the
trusted, long-lived side and says where it is; the panel is the least trusted device on the LAN, so it only
asks, and only while it has no server. A server is any program that serves panels; the panel knows no product.

## accepts

- a server advertises the DNS-SD service `_lumilang._tcp` with exactly the TXT keys `v=1`, `id` (the server's id), `name`, `tr` (`ws`, or `wss` where the server itself speaks TLS), `path`, `pair=2` (the join it speaks, SEC-36) and, where it speaks plain and is reached over TLS as well, `tls` (`<host>:<port>` of that endpoint); no login, code or product word (Home Assistant test of the record builder)
- it advertises only while its LAN broker listens and withdraws the record when it stops (Home Assistant test)
- a panel queries for any server only while it has no server kept and its setup screen is open; a panel bound to the cloud sends no mDNS query, and no panel answers one (host test, fake querier)
- a panel that found its server (PROV-4, step 7) queries, once its stored address has stopped answering, only for the record whose `id` is its own server's, and dials a found endpoint only after the server there proves the pairing key (SEC-36); no user step (host test, fake querier; lab run with the server's address moved, time to reconnect in the PR)
- a server answers the one-shot query with PTR, SRV and TXT in one unicast response; the panel takes the server's address from that response's source and its port from the SRV, so it decodes no name and keeps no A record (host test)
- found servers are kept one per `id` and address, at most 8, a name cut to 47 bytes; the panel offers itself to at most 4 at once and logs any it leaves out; a record without `v=1` or with an unknown `tr` is skipped and logged (host test)
- when no server answers within 10 s the screen says so, keeps looking and offers to type an address, which takes the same path as a found server; a bare host means `ws://<host>:8123/api/lumilang/mqtt`, `http://` and `https://` addresses mean the same path there (host test)
- the querier's flash per chip and its heap while browsing are stated from CI's size report and a host heap trace; no static RAM stays when the setup screen closes, and the join reuses what the image already links (the MQTT client, SHA-256, json_stream, the setup screens) (MEA-1)
- on a LAN with internet blocked, the Linux panel process finds a Home Assistant's record and lists it (lab run, timings in the PR)

## note

Concept section 17. Measured on 2026-12-24 (lab build, esp32c3-4mb): espressif/mdns as a querier cost about 39 KB of other firmware, so the panel sends one hand-written question instead (DEC-433). A server's address may change (a restart under DHCP or a new pod address), so a joined panel finds it again by its stable `id`. The owner decided on 2026-10-04 that panels are claimed in the Home Assistant integration; this keeps that and moves the announcement to the server (DEC-433), so the panel needs no mDNS responder and no HTTP server on the LAN. QEMU's user-mode network carries no multicast, so QEMU proves the typed-address path and the Linux panel process proves discovery; a board run waits for the owner. Improv Serial may still bring Wi-Fi; this starts once Wi-Fi is up.
