# SEC-36 — A panel joins a server on its LAN only with the code on its glass, and only while it has no server

## need

The person adding a panel must be sure the card on the server is the panel in front of them, and nothing on the network may
move a set-up panel to another server or into local mode. The panel's own glass is the only proof: it shows six digits and
the person types them into the server. The Android app is a panel here like any other.

## accepts

- a panel without a server signs in to each server it offers itself to (PROV-4) as a guest (username `guest`, no password, client id its own id, which no login or configured panel holds) and may only publish its non-retained `up/announce` with `"pair":2` and a `nonce` of 32 lowercase hex and `up/adopt`, and subscribe to its `dn/adopt`; any other publish or subscribe ends the connection (Home Assistant broker test)
- a panel that joined on the LAN signs in as a guest under its own id only to ask the server to prove its pairing key: the broker admits such a verify guest only under an id that holds a pairing key, and it may only publish `up/verify` `{"nonce":<32 hex>}` and subscribe to `dn/verify`; a guest under an id an install link's login holds is refused (Home Assistant broker test)
- the server holds at most 8 guests under ids it does not know and 8 more under ids of panels it holds, 2 per address and 6 per IPv6 /64, each for at most 10 minutes; a guest that says nothing for 15 seconds leaves, misuse, an oversized packet and a flood each end the connection and count as a bad login, and a guest never replaces a signed-in panel, another waiting panel still connected, nor a guest from another address under the same client id (Home Assistant broker test)
- a guest's messages reach nothing but the pairing: no entity, no panel setting and no other connection (Home Assistant broker test)
- the glass shows one six-digit code, drawn fresh for each window and offered to all those servers at once; no message carries the code or a value it can be tested against (host test and Home Assistant test)
- the code is checked with a password-authenticated key exchange, CPace-X25519-SHA512 (draft-irtf-cfrg-cpace-21), one exchange for each code the person types: the server sends `2.<nonce, 32 hex>.<share, 64 hex>.<server id>` on `dn/adopt`, the panel answers `{"y":"<share, 64 hex>"}` on `up/adopt`; the exchange is bound to both nonces, the panel's id and the server's id (host test and Home Assistant test)
- a share of low order ends the exchange on either side; tags are compared in constant time, scalars, nonces and codes come from the hardware's random numbers or the system's, and scalars, shared values and the secret are wiped after use on the panel (host test; review)
- the server then sends `<tag, 64 hex>.<sealed login, hex>` on `dn/adopt`, sealed with AES-256-GCM under a key only the right code yields, the body holding `v` 2, `server`, `uri`, the panel's own `login` and `password` and, for a `wss://` address, `tls` (SEC-37); the panel answers `{"ok":"<tag, 64 hex>"}` and only a right tag stores the login and adds the panel, so an attempt that ends early, at whatever step, leaves no login behind on either side: the server ends one the panel did not confirm in time or that no entry came of, and the panel drops one whose confirmation the server did not take; the pairing key is derived on both sides and never sent (Home Assistant test)
- before a panel with a server kept sends its login to a found endpoint, the server answers its `up/verify` with `HMAC(key, "verify." nonce "." server id "." host:port the panel dialed)` on `dn/verify`, taking host:port from the connection's local address (an IPv6 host in brackets); any other answer, or none within 5 s, and the panel does not dial that endpoint with its login (host test, fake server; Home Assistant test)
- panel and server pass the same vectors: `vectors/lan-join-cpace.json` (the draft's own, refused shares, whole joins) and `vectors/lan-join-hmac.json` (`verify`) (host test and Home Assistant test)
- the panel keeps the login only when the server's tag verifies and the body names that server; a code allows three exchanges over all servers together, counted before the panel answers, and after a wrong third the panel shows a new code and nonce, on which nothing of an exchange begun under the old one is answered (host test)
- a side that does not speak this exchange is never answered with another one: the panel says that Home Assistant needs an update when only servers without the TXT key `pair=2` answer, and a server opens no card for an announce without `"pair":2` (host test and Home Assistant test)
- a server allows a panel nine exchanges in one window, and a panel allows one server nine; then that server is answered nothing more and the panel stays open to the others (host test and Home Assistant test)
- a panel with a server kept, or bound to the cloud, opens no guest window and ignores `dn/adopt`; only Forget server on its own Settings or a factory reset opens one again (host test)

## note

A code can only be tried in an exchange with the panel or the server, three times per code. A wrong code cannot be told from a disturbed connection. A server behind a port mapping (a published container port, a NAT) sees another local address than the panel dialed, so its verify fails and the panel joins again only after Forget server. The verify answer names the endpoint the panel dialed, so a fake answer that relays to the real server still fails. A panel on the cloud keeps SEC-11 and SEC-15.
