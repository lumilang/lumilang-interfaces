# SEC-8 — Through a cloud broker a board acts only on messages a trusted key signed, and signs its own; on the home's own broker neither is asked for

## need

If the broker, relay, fleet API or account service is compromised, the
attacker can observe every message and disrupt delivery, but must never be
able to produce a message a board will act on. Control points (Home Assistant
and the like) each hold a keypair, and a board acts only on a control message
signed by a trusted key. A board also signs its own outgoing messages (health,
emits, events), so a compromised broker cannot inject a fake "the keypad was
tapped". None of this is asked for on a broker inside the home: the person there is
trusted, and a key nobody set up must not stop a panel. A narrow operator keypair may sign one message type (a notification
banner) with fixed, limited power, never a control verb or an emit binding.

Integrity and authorization are guaranteed; confidentiality and availability
are not (an attacker can read traffic and force reject cycles). SEC-1 draws
the transport boundary this extends; OTA-2 (display-fleet#1002) and DEV-14
(display-fleet#1071) already verify signatures on-device, and this moves the
pattern from images to messages.

## accepts

- on a broker outside the home a board acts on a control message only if its signature verifies against a public key in the board's trust list; an unsigned message, or one signed by a key not in that list, produces no control effect
- on a broker outside the home a board's own outgoing health and event messages carry the board's signature, verifiable against a key it publishes, so a compromised broker cannot inject a message in the board's name
- on a broker inside the home an unsigned screen, value or control message works, with no key to set up (test)
- a board cannot be brought to take unsigned messages from a broker outside the home by anything that broker sends (test)
- an operator key's signature is accepted for the one message type the firmware defines for it, and the firmware refuses to let that signature satisfy a control verb or bind an emit
- on a broker outside the home a chosen unsigned or wrongly-signed test message never produces the effect it names, whatever the attacker who forged it controls on the broker side

## note

2026-12-23: signatures are for brokers outside the home only. Not decided here, on purpose: the signature algorithm (Ed25519 against OTA-2's
RSA-3072; it needs a measured verify cost on the esp32c3), the
key-distribution and pairing flow (likely WEB-16's USB install, unconfirmed),
replay protection (a nonce or counter per trusted key, not designed), and
payload confidentiality (TLS plus signing is the bar). Open concern: a board
stores its own private key and every trusted public key, a list that only
grows, and nothing says how a small device's key storage scales. 2026-10-04: SEC-10's identity key is the signing key, under a distinct
label; ECDSA P-256 is already in the TLS stack, so it adds no verifier code,
and the C3 measurement still decides.
