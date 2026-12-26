# SEC-40 — A panel on HTTPS stays on HTTPS, and a changed pinned certificate needs a new pairing

## need

A pin or a TLS address protects nothing if whoever breaks it is answered with the plain connection instead.

## accepts

- a panel kept on `wss://` never dials `ws://`, whatever a record or a server answers; one kept on `ws://` follows its server to `wss://` once the pairing key proves the address and its `tls` (host test)
- a pinned certificate that changed is refused, the panel says so, and pairing again is what mends it (host test)
- where the server is reached over both, the person picks while adding the panel, with HTTPS preselected; where it is reached over one, nobody is asked (Home Assistant test)
