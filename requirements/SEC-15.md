# SEC-15 — A cloud claim over the LAN needs the pop on the glass, and a LAN attacker gains nothing

## need

The LAN claim moves broker settings or a cloud sign request over a network anyone nearby can read, so only the person who can read the glass may complete it, and a spoofed announce, a relay or a replay must give an attacker nothing.

## accepts

- firmware and plugin agree on shared test vectors for the exchange: ephemeral ECDH on P-256, key derivation that includes the pop, and a MAC each way (host test, both sides)
- a wrong pop sends no secret: the host verifies the panel's MAC before sending anything, and the panel decrypts nothing before the host's MAC verifies (host test)
- a relay with substituted ephemeral keys fails, and a recorded exchange neither replays nor decrypts (host test)
- 3 bad tries close the window and re-roll the pop; 1000 sessions yield no extra try; one session and one success at a time (host test)
- the pop is 80 bits, never in a LAN announcement, regenerated at every window open, and shown on the glass as a QR and as 16 characters in groups of four (host test, QEMU screenshot)
- in cloud mode the panel signs the server nonce as SEC-11 requires and no panel key reaches Home Assistant; in local mode nothing reaches the registry (plugin and API test)

## note

Concept sections 17.3 to 17.6. HTTP on the existing server with an application-layer channel, no TLS server on the panel. Open: pop shape (T17), window length (T18), whether Home Assistant is a cloud claim client with a `keys.register` scope (T19), and a broker login for Home Assistant without Supervisor (T20).

T20 (a broker login for Home Assistant without Supervisor) is answered by HA-62: the claim hands over the panel's login on HA's own endpoint, so no broker, add-on or Supervisor is involved. The claim exchange is unchanged.

A panel joining a local server on its LAN uses SEC-36's six-digit code instead, since the owner decided on 2026-12-23 that local setups may be plain and unsigned; this exchange covers the cloud claim only.
