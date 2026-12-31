# SEC-45 — Paired panels reach the AI service through one public pairing server where every device and account is presumed hostile

## need

A panel without a server of its own needs a public place to pair and to receive the AI's screens. That place must work from guest and company networks, and must keep each panel apart from every other panel and account. A panel must trust the AI service's key, not the server in between, so a broken-in public entry or broker cannot speak for the service.

## accepts

- pairing and the AI link run on the existing servers behind lumilang.ai, reached over HTTPS and WebSocket with TLS on port 443, and the panel checks that name; no separate server, name or client certificate (test on a guest network)
- each panel reaches only its own channel; a registered panel that tries another panel's channel, a wildcard, a retained message or a last will gets nothing (test)
- proposed: the panel logs in with a password it got sealed at pairing, sent only over TLS to the checked name, and opens each session with a signature by its own key; a copied password or a recorded opening opens no session and signs nothing (test)
- frames to the panel are signed by the AI service's key for one session, with a rising sequence, so one recorded before a restart or in another session is refused; the panel acts on no other frame (host test with a hostile broker)
- proposed: what the panel sends up is signed by its own key (test)
- proposed: the panel learns the service key at pairing only if a root key built into the firmware has signed it; the root's private half is kept offline (host test with a key the root did not sign)
- proposed: what the panel sends up is also encrypted for the service; screens sent down are signed, not encrypted (test)
- the AI path never touches a home's own broker (test)
- proposed: the server keeps the panel's id, public key, board, name and times; no code, and the name of a code's window until a minute after it closed; screens and taps are not kept (review of the stored data)

## note

Decided 2026-12-19: panels trust a key the AI service holds, not the broker. Decided 2026-12-26: each panel has its own channel only it and the service read; no insecure tunnel into an existing broker. Decided 2026-12-27: containers count as isolation; pairing runs on the existing servers behind lumilang.ai, with no separate server. Lines marked "proposed" await a decision.
