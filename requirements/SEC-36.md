# SEC-36 — A panel joins a server on its LAN only with the code on its glass, and only while it has no server

## need

The owner decided on 2026-12-23 that local setups may be plain and unsigned and their users are trusted; still, the person adding a
panel must be sure the card in Home Assistant is the panel in front of them, and nothing on the network may
move a set-up panel to another server or into local mode. The panel's own glass is the only proof.

## accepts

- a panel without a server signs in to the server it chose as a guest (username `guest`, no password, client id its own id, which no login or configured panel holds) and may only publish its non-retained `up/announce` with an `adopt` nonce of 16 lowercase hex and `up/adopt`, and subscribe to its `dn/adopt`; any other publish or subscribe ends the connection (Home Assistant broker test)
- a panel that joined on the LAN signs in as a guest under its own id only to ask the server to prove its pairing key: the broker admits such a verify guest only under an id that holds a pairing key, and it may only publish `up/verify` `{"nonce":<32 hex>}` and subscribe to `dn/verify`; a guest under an id an install link's login holds is refused (Home Assistant broker test)
- the server holds at most 4 guests, 2 per address, each for at most 10 minutes, and counts a guest's misuse as a bad login; a guest never replaces a signed-in panel, nor a guest from another address, under the same client id (Home Assistant broker test)
- the glass shows the server's name and a six-digit code drawn fresh for each window; no message the panel sends carries the code (host test)
- for each code the person types, the server sends `c.<32 hex challenge>` on `dn/adopt` and the panel answers `{"proof":HMAC(code, "proof." nonce "." challenge)}` on `up/adopt`; a wrong proof gets `wrong` and nothing else, so a guest that does not know the code is never sent a login nor added (Home Assistant test, attacker guest)
- on a right proof the server sends `<HMAC(code, nonce "." body)>.<body>` on `dn/adopt`, the body holding `v`, `server`, `uri`, the panel's own `login` and `password`, and a 64-hex pairing `key`; the panel answers `{"ok":true}` and is added only then (Home Assistant test)
- before a panel with a server kept sends its login to a found endpoint, the server answers its `up/verify` with `HMAC(key, "verify." nonce "." server id "." host:port the panel dialed)` on `dn/verify`, taking host:port from the connection's local address (an IPv6 host in brackets); any other answer, or none within 5 s, and the panel does not dial that endpoint with its login (host test, fake server; Home Assistant test)
- all MACs are lowercase hex HMAC-SHA256 with the key as ASCII; panel and server pass the same vectors (`vectors/lan-join-hmac.json`: `vectors`, `proofs`, `verify`) (host test and Home Assistant test)
- the panel keeps the login only when the MAC verifies; three wrong codes draw a new code and nonce, and the card says so (host test)
- a panel with a server kept, or bound to the cloud, opens no guest window and ignores `dn/adopt`; only Forget server on its own Settings or a factory reset opens one again (host test)
- an end-to-end lab run with internet blocked: new panel found, code confirmed, first screen shown and a tap reaching Home Assistant, then the same after a factory reset, with timings (lab run)

## note

Residual risk, stated in the Home Assistant docs: during the open window an active attacker on the LAN who answers the mDNS query can take one proof and try all codes offline, and a passive one who records a join over plain MQTT reads its login and pairing key; both are the reach plain local MQTT already gives them. A server behind a port mapping (a published container port, a NAT) sees another local address than the panel dialed, so its verify fails and the panel joins again only after Forget server. The verify answer names the endpoint the panel dialed, so a fake answer that relays to the real server still fails. A panel on the cloud keeps SEC-11 and SEC-15.
