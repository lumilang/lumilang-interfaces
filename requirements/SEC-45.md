# SEC-45 — Paired panels reach the AI service through one public pairing server where every device and account is presumed hostile

## need

A panel without a server of its own needs a public place to pair and to receive the AI's screens. That place must work from guest and company networks, and must keep each panel apart from every other panel and account. A panel must trust the AI service's key, not the server in between, so a broken-in public entry or broker cannot speak for the service.

## accepts

- pairing and the AI link run on the existing servers behind lumilang.ai, reached over HTTPS and WebSocket with TLS on port 443, and the panel checks that name; no separate server, name or client certificate (test on a guest network)
- each panel reaches only its own channel; a registered panel that tries another panel's channel, a wildcard, a retained message or a last will gets nothing (test)
- proposed: the panel logs in with a password it got sealed at pairing, sent only over TLS to the checked name, and opens each session with an exchange that proves its own key and the service's; a copied password or a recorded opening opens no session (test)
- every message in both directions is encrypted and authenticated with keys made new for that session, from keys both ends have kept since pairing; one that is recorded, repeated, out of turn, changed or from another session does nothing (the shared session cases, on both sides)
- after a lost connection or a restart of either side a new session starts, and nothing that was open in the old one is answered, drawn or sent later (the shared session cases)
- the exchange and its ciphers are published ones, used unchanged, and an older version is refused, never agreed on (published test vectors, on both sides)
- proposed: the panel learns the service key at pairing only if a root key built into the firmware has signed it; the root's private half is kept offline (host test with a key the root did not sign)
- the AI path never touches a home's own broker (test)
- proposed: the server keeps the panel's id, public key, board, name and times; no code, and the name of a code's window until a minute after it closed; screens and taps are not kept (review of the stored data)

## note

Decided 2026-12-19: panels trust a key the AI service holds, not the broker. Decided 2026-12-26: each panel has its own channel only it and the service read; no insecure tunnel into an existing broker. Decided 2026-12-27: containers count as isolation; pairing runs on the existing servers behind lumilang.ai, with no separate server. Decided 2026-12-31: contract version 3, with everything encrypted both ways. Lines marked "proposed" await a decision.
