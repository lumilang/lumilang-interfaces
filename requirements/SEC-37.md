# SEC-37 — A panel signs in over plain HTTP or HTTPS, and over HTTPS only where the certificate is the one its pairing vouched for

## need

Most homes serve Home Assistant over plain HTTP, some over HTTPS with a public certificate and some with one they signed
themselves. The person decides which; none is forced. A panel that accepted any certificate would only look safe, and one
that knew public certificates alone would lock out every self-signed server. The pairing (SEC-36) is the moment
both sides know each other, so the server says there how its certificate is to be checked.

## accepts

- a panel pairs, signs in and reconnects over plain HTTP, over HTTPS with a public certificate and over HTTPS with a self-signed one (lab run of each)
- where a server is reached over both, its record offers both (PROV-2) (Home Assistant test)
- a join and an address check may cross TLS whose certificate nobody has checked yet; nothing crosses it that the code or the pairing key does not protect, and no login is sent on such a connection (host test; review)
- for a `wss://` address the sealed login carries `tls`: `name:<host name>` when the certificate chains to a public authority, or `pin:<SHA-256 of the certificate, 64 hex>` when it does not; a `wss://` login without it is refused (host test and Home Assistant test)
- the address and the certificate sealed there are ones the server's own settings name; what the panel came through is never taken instead, so a relay that passes a whole join on is not kept, and where the settings name no HTTPS address for a panel that came over HTTPS the join ends with a message that says so (Home Assistant test with a relay)
- with `name` the panel checks the chain against its own list of authorities and that name; with `pin` it takes that one certificate and no other; a certificate that fails is never sent the login (host test against real TLS servers: public chain, self-signed, another self-signed, expired)
- the answer that proves a found endpoint (SEC-36) covers the `tls` to check there: `HMAC(key, "verify." nonce "." server id "." host:port "." tls)`, sent as `<mac>.<tls>` (host test and Home Assistant test)

## note

Without TLS the pairing and the login's delivery stay protected, but every later connection carries the panel's login, its screens
and its taps in the clear: someone on that network can read and change them. A proxy that holds the certificate is dialled by its
own host name, so a move of the server behind it changes nothing for the panel.
